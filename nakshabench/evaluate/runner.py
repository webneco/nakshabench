"""Bounded, resumable model evaluation and error labelling."""
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from dataclasses import dataclass, replace
from hashlib import sha256
from itertools import zip_longest
from os import environ
from pathlib import Path
from random import uniform
from threading import Lock
from time import monotonic, sleep

from nakshabench.config import ASSETS, Config
from nakshabench.evaluate.adapters import KEY_NAMES, Adapter, Reply, adapter_for
from nakshabench.evaluate.cache import Cache, exclusive_run
from nakshabench.evaluate.parser import parse_answer
from nakshabench.io import read_json, read_jsonl, write_json, write_jsonl
from nakshabench.schemas import Answer, Result, Task
from nakshabench.verifier import Verifier


@dataclass(frozen=True)
class Model:
    provider: str
    model_id: str
    mode: str = "vision"

    @property
    def display_name(self) -> str:
        return self.model_id if self.mode == "vision" else f"{self.mode}:{self.model_id}"


class RateLimiter:
    def __init__(self, rate: float) -> None:
        self.interval = 1 / rate
        self.next_call = 0.
        self.lock = Lock()

    def wait(self) -> None:
        with self.lock:
            now = monotonic()
            scheduled = max(self.next_call, now)
            self.next_call = scheduled + self.interval
        if scheduled > now:
            sleep(scheduled - now)


def selected_models(config: Config, requested: str) -> list[Model]:
    configured = {model_id: Model(provider, model_id) for provider, ids in config.models.items()
                  for model_id in ids}
    if requested == "all":
        available = [model for model in configured.values() if environ.get(KEY_NAMES[model.provider])]
        if available:
            return available
        requested = "mock"
    names = ["oracle", "random"] if requested == "mock" else [name.strip() for name in requested.split(",")]
    models = []
    for name in dict.fromkeys(names):
        if name in {"oracle", "random"}:
            models.append(Model("offline", name))
        elif name not in configured:
            raise ValueError(f"Model {name!r} is missing from the configuration")
        else:
            model = configured[name]
            if not environ.get(KEY_NAMES[model.provider]):
                raise ValueError(f"Set {KEY_NAMES[model.provider]} in the environment for {name!r}")
            models.append(model)
    return models


def configured_blind(config: Config) -> Model | None:
    available = {model: provider for provider, models in config.models.items()
                 if environ.get(KEY_NAMES[provider]) for model in models}
    if config.blind_model is not None:
        if config.blind_model in available:
            return Model(available[config.blind_model], config.blind_model, "blind")
        return None
    if available:
        model, provider = next(iter(available.items()))
        return Model(provider, model, "blind")
    return None


def dataset_file(root: Path, relative: str) -> Path:
    candidate = (root / relative).resolve()
    if not candidate.is_relative_to(root.resolve()):
        raise ValueError(f"Dataset asset escapes its root: {relative}")
    return candidate


def _status(error: Exception) -> int | None:
    value = getattr(error, "status_code", None) or getattr(error, "code", None)
    return value if isinstance(value, int) else None


def _error_label(error: Exception) -> str:
    # Only retain exception type and status. Provider error bodies can
    # contain headers, request fragments, or echoed credentials.
    name = type(error).__name__
    status = _status(error)
    return f"{name} (HTTP {status})" if status is not None else name


def _script_misread(expected: int, received: int, config: Config) -> bool:
    first, second = str(expected), str(received)
    if len(first) != len(second):
        return False
    differences = [(a, b) for a, b in zip(first, second) if a != b]
    return len(differences) == 1 and differences[0][1] in config.script_misreads.get(differences[0][0], [])


def error_category(task: Task, answer: Answer | None, verifier: Verifier, config: Config) -> str | None:
    if answer is None:
        return "parse_failure"
    if answer == task.answer:
        return None
    if task.is_north_probe and answer == task.naive_answer:
        return "ignored_north"
    if isinstance(answer, int) and isinstance(task.answer, int):
        if task.answer_type == "integer" and abs(answer - task.answer) == 1:
            return "off_by_one"
        if task.answer_type == "plot_id":
            if task.knobs.script == "devanagari" and _script_misread(task.answer, answer, config):
                return "wrong_script_read"
            if verifier.neighbours(task.answer).get(answer, 0.) >= config.adjacent_m:
                return "neighbour_confusion"
    return "other"


def _request(adapter: Adapter, model: Model, prompt: str, image: bytes | None, task: Task,
             limiter: RateLimiter, config: Config, cache: Cache) -> tuple[Reply, float, str | None]:
    start = monotonic()
    limit = config.max_best_guess_calls if model.mode == "blind_guess" else config.max_calls_per_model
    for attempt in range(config.retries + 1):
        if model.provider != "offline":
            limiter.wait()
        if not cache.start_attempt(model.provider, model.model_id, limit,
                                   task.task_id, model.mode):
            return Reply(""), (monotonic() - start) * 1000, "call_budget_exhausted"
        try:
            reply = adapter.complete(prompt, image, task)
            credential = environ.get(KEY_NAMES.get(model.provider, ""), "")
            if credential:
                reply = replace(reply, text=reply.text.replace(credential, "[credential redacted]"))
            return reply, (monotonic() - start) * 1000, None
        except Exception as error:
            status = _status(error)
            retryable = status is not None and (status == 429 or 500 <= status <= 599)
            if not retryable or attempt == config.retries or model.provider == "offline":
                return Reply(""), (monotonic() - start) * 1000, _error_label(error)
            sleep(min(16., 2. ** attempt) + uniform(0., .35))
    raise AssertionError("Retry loop did not record an outcome")


def _family_sample(tasks: list[Task], limit: int, seed: int) -> list[Task]:
    families: dict[str, list[Task]] = {}
    ranked = sorted(tasks, key=lambda task: sha256(f"{seed}:{task.task_id}".encode("utf-8")).digest())
    for task in ranked:
        families.setdefault(task.family, []).append(task)
    rounds = zip_longest(*(families[family] for family in sorted(families)))
    return [task for group in rounds for task in group if task is not None][:limit]


def run_evaluation(tasks_path: Path, results_dir: Path, config: Config, models: list[Model],
                   *, smoke: bool = False) -> dict:
    tasks = [Task.model_validate(row) for row in read_jsonl(tasks_path)]
    if len({task.task_id for task in tasks}) != len(tasks):
        raise ValueError("Evaluation dataset has duplicate task IDs")
    if not tasks:
        raise ValueError("Evaluation dataset is empty")
    if smoke:
        # Cover the different answer formats before adding another task from a distinct family.
        by_type = {task.answer_type: task for task in reversed(tasks)}
        sample = list(by_type.values())
        families = {task.family for task in sample}
        for task in tasks:
            if len(sample) >= 5:
                break
            if task.family not in families:
                sample.append(task)
                families.add(task.family)
        tasks = (sample + [task for task in tasks if task not in sample])[:5]
    dataset_identity = sha256(tasks_path.read_bytes()).hexdigest()
    root = tasks_path.parent
    scenes = {task.map_id: task.scene_path for task in tasks}
    verifiers = {key: Verifier(read_json(dataset_file(root, path)), config.model_dump())
                 for key, path in scenes.items()}
    images = {path: dataset_file(root, path).read_bytes() for path in {task.image_path for task in tasks}}
    image_digests = {path: sha256(image).hexdigest() for path, image in images.items()}
    with exclusive_run(results_dir):
        cache = Cache(results_dir)
        index_path = results_dir / ("smoke.json" if smoke else "index.json")
        index = read_json(index_path) if index_path.exists() else {}
        entries = index.get("models", {}) if index.get("tasks_sha256") == dataset_identity else {}
        for model in models:
            prompt_version = "blind-guess-v1" if model.mode == "blind_guess" else config.prompt_version
            prompt_text = (ASSETS / "config" / "prompts" / f"{prompt_version}.txt").read_text(encoding="utf-8")
            selected = tasks
            if model.mode == "blind_guess":
                selected = _family_sample(tasks, config.max_best_guess_calls, config.seed)
            halt_reason = None
            try:
                adapter = adapter_for(model.provider, model.model_id, config)
            except Exception as error:
                adapter = None
                halt_reason = f"adapter_initialization_failed: {_error_label(error)}"
            limiter = RateLimiter(config.requests_per_second)

            def evaluate(task: Task) -> Result:
                prompt = prompt_text.format(question=task.question)
                image = images[task.image_path] if model.mode == "vision" else None
                settings = str(config.seed) if model.provider == "offline" else ""
                if model.provider == "anthropic":
                    settings = repr((config.max_output_tokens, config.anthropic_effort,
                                     model.model_id in config.temperature_zero_exceptions))
                fingerprint = sha256((prompt + (image_digests[task.image_path] if image else "")
                                      + settings).encode("utf-8")).hexdigest()
                key = (task.task_id, model.model_id, prompt_version, model.provider, model.mode, fingerprint)
                previous = cache.get(key)
                if previous:
                    # Regrade cached text against the current checked answer.
                    answer = parse_answer(previous.raw_response, task.answer_type) if previous.error is None else None
                    category = ("provider_error" if previous.error else
                                error_category(task, answer, verifiers[task.map_id], config))
                    return previous.model_copy(update={"parsed_answer": answer, "error_type": category,
                                                       "correct": previous.error is None and answer == task.answer})
                if adapter is None or halt_reason:
                    reply, latency, error = Reply(""), 0., halt_reason
                else:
                    reply, latency, error = _request(adapter, model, prompt, image, task, limiter, config, cache)
                answer = parse_answer(reply.text, task.answer_type) if error is None else None
                category = ("provider_error" if error else error_category(task, answer, verifiers[task.map_id], config))
                result = Result(task_id=task.task_id, model_id=model.model_id, provider=model.provider,
                                prompt_version=prompt_version, raw_response=reply.text, parsed_answer=answer,
                                correct=error is None and answer == task.answer, error_type=category, latency_ms=latency,
                                input_tokens=reply.input_tokens, output_tokens=reply.output_tokens, error=error)
                if error is None:
                    cache.put(key, result)
                return result

            rows = []
            streak = 0
            with ThreadPoolExecutor(max_workers=config.concurrency) as workers:
                for offset in range(0, len(selected), config.concurrency):
                    batch = selected[offset:offset + config.concurrency]
                    for result in workers.map(evaluate, batch):
                        rows.append(result)
                        streak = streak + 1 if result.error else 0
                    if model.provider != "offline" and halt_reason is None:
                        if rows[-1].error == "call_budget_exhausted":
                            halt_reason = "call_budget_exhausted"
                        elif streak >= config.provider_failure_streak:
                            halt_reason = "provider_halted_after_repeated_errors"
            filename = "model-" + sha256(model.display_name.encode("utf-8")).hexdigest()[:16] + ".jsonl"
            if smoke:
                filename = "smoke-" + filename
            write_jsonl(results_dir / filename, rows)
            failures = Counter(result.error for result in rows if result.error is not None)
            entries[model.display_name] = {"file": filename, "provider": model.provider, "mode": model.mode,
                                           "model_id": model.model_id, "prompt_version": prompt_version,
                                           "correct": sum(result.correct for result in rows), "total": len(rows),
                                           "call_errors": failures.total(), "failure_reasons": dict(failures),
                                           "cached": sum(result.cached for result in rows)}
            if model.mode == "blind_guess":
                entries[model.display_name].update({"dataset_total": len(tasks), "call_budget": config.max_best_guess_calls})
            index = {"tasks_sha256": dataset_identity, "models": entries}
            write_json(index_path, index)
        return index


def run_live_evaluation(tasks_path: Path, results_dir: Path, config: Config) -> dict:
    """Run configured live models and the explicit blind model, recording missing inputs."""
    return live_evaluation_status(tasks_path, results_dir, config, evaluate=True)


def live_evaluation_status(tasks_path: Path, results_dir: Path, config: Config, *, evaluate: bool = False) -> dict:
    fingerprint = sha256(tasks_path.read_bytes()).hexdigest()
    requested = [Model(provider, model) for provider, ids in config.models.items() for model in ids]
    planned = {model.display_name: model for model in requested}
    issues = []
    if not planned:
        issues.append("Exact vision model IDs have not been configured.")
    if config.blind_model:
        vision = planned[config.blind_model]
        blind = Model(vision.provider, vision.model_id, "blind")
        planned[blind.display_name] = blind
    else:
        issues.append("The model for the question-only baseline has not been configured.")
    expected_providers = {model.provider for model in planned.values()}
    missing = sorted(provider for provider in expected_providers if not environ.get(KEY_NAMES[provider]))
    if missing:
        issues.append(f"Credentials are unavailable in the evaluator for {', '.join(missing)}.")
    ready = [model for model in planned.values() if model.provider not in missing]
    index_path = results_dir / "index.json"
    if evaluate and ready:
        index = run_evaluation(tasks_path, results_dir, config, ready)
    else:
        index = read_json(index_path) if index_path.exists() else {}
    entries = index["models"] if index.get("tasks_sha256") == fingerprint else {}
    records = {}
    for name, model in planned.items():
        entry = entries.get(name)
        if entry is None:
            state = "missing_credentials" if model.provider in missing else "not_run"
            records[name] = {"provider": model.provider, "mode": model.mode, "status": state}
            continue
        errors = entry["call_errors"]
        total = entry["total"]
        state = "complete" if errors == 0 else ("unavailable" if errors == total else "partial")
        records[name] = {"provider": model.provider, "mode": model.mode, "status": state, "total": total,
                         "scored": total - errors, "failure_reasons": entry["failure_reasons"]}
    status = "pending" if not ready else ("complete" if not issues and all(
        record["status"] == "complete" for record in records.values()) else "partial")
    summary = {"tasks_sha256": fingerprint, "status": status, "issues": issues, "models": records}
    write_json(results_dir / "live_status.json", summary)
    return summary
