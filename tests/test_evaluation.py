from pathlib import Path
from time import monotonic

import pytest

from nakshabench.config import load_config
from nakshabench.evaluate import runner
from nakshabench.evaluate.adapters import Reply
from nakshabench.evaluate.baselines import run_baselines
from nakshabench.evaluate.cache import Cache, exclusive_run
from nakshabench.evaluate.parser import parse_answer
from nakshabench.evaluate.runner import Model, RateLimiter, run_evaluation, selected_models
from nakshabench.generate.pipeline import generate
from nakshabench.io import read_jsonl
from nakshabench.schemas import Task


@pytest.mark.parametrize("text,kind,expected", [
    ("ANSWER: 109\nANSWER: ४७", "plot_id", 47),
    ("The count is 7. It looks clear.", "integer", 7),
    ("ANSWER: 1.25", "integer", None),
    ("Answer: TRUE", "yes_no", "yes"),
    ("ANSWER: नहीं", "yes_no", "no"),
    ("[d]", "choice", "D"),
    ("The appropriate option is (c).", "choice", "C"),
    ("Unreadable", "plot_id", None),
])
def test_parser(text: str, kind: str, expected: str | int | None) -> None:
    assert parse_answer(text, kind) == expected


def test_offline_evaluation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = load_config(n_maps=4, n_tasks=14)
    start = monotonic()
    dataset = tmp_path / "tiny dataset"
    results = tmp_path / "offline results"
    generate(config, dataset)
    path = dataset / "tasks.jsonl"
    models = selected_models(config, "mock")
    index = run_evaluation(path, results, config, models)
    assert index["models"]["oracle"]["correct"] == 14
    assert index["models"]["oracle"]["call_errors"] == 0
    cached = run_evaluation(path, results, config, models)
    assert all(entry["cached"] == 14 for entry in cached["models"].values())
    assert len(read_jsonl(results / "attempts.jsonl")) == 28
    baseline = run_baselines(path, results, config, blind=False)
    assert baseline["blind"]["status"] == "pending"
    assert baseline["chance"]["random_support_valid"]
    assert monotonic() - start < 90

    class Retryable(Exception):
        status_code = 429

    class FlakyAdapter:
        calls = 0

        def complete(self, prompt: str, image: bytes | None, task: Task) -> Reply:
            self.calls += 1
            if self.calls == 1:
                raise Retryable()
            return Reply("ANSWER: yes")

    monkeypatch.setattr(runner, "sleep", lambda _seconds: None)
    settings = config.model_copy(update={"max_calls_per_model": 2})
    task = Task.model_validate(read_jsonl(path)[0])
    model = Model("gemini", "test-fixture")
    flaky = FlakyAdapter()
    physical = tmp_path / "budget"
    with exclusive_run(physical):
        reply, _, error = runner._request(flaky, model, "", None, task, RateLimiter(100), settings, Cache(physical))
        assert error is None and reply.text == "ANSWER: yes"
    with exclusive_run(physical):
        _, _, error = runner._request(flaky, model, "", None, task, RateLimiter(100), settings, Cache(physical))
        assert error == "call_budget_exhausted"
        assert flaky.calls == 2


def test_live_failures_leave_other_models_available(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = load_config(n_maps=4, n_tasks=14).model_copy(update={
        "models": {"gemini": ["fixture-gemini"], "openrouter": ["fixture-router"]},
        "blind_model": "fixture-gemini",
        "concurrency": 1,
    })
    gemini_key, router_key = "fixture credential", "second fixture credential"
    monkeypatch.setenv("GEMINI_API_KEY", gemini_key)
    monkeypatch.setenv("OPENROUTER_API_KEY", router_key)
    monkeypatch.setattr(RateLimiter, "wait", lambda _limiter: None)

    class BrokenAdapter:
        def complete(self, prompt: str, image: bytes | None, task: Task) -> Reply:
            raise RuntimeError(gemini_key)

    class WorkingAdapter:
        def complete(self, prompt: str, image: bytes | None, task: Task) -> Reply:
            return Reply(f"{router_key}\u2014उ\nANSWER: {task.answer}")

    def adapter(provider: str, model: str, config: object) -> BrokenAdapter | WorkingAdapter:
        return BrokenAdapter() if provider == "gemini" else WorkingAdapter()

    monkeypatch.setattr(runner, "adapter_for", adapter)
    data = tmp_path / "dataset"
    generate(config, data)
    results = tmp_path / "results"
    state = runner.run_live_evaluation(data / "tasks.jsonl", results, config)
    assert state["status"] == "partial"
    assert state["models"]["fixture-gemini"]["failure_reasons"] == {
        "RuntimeError": 3,
        "provider_halted_after_repeated_errors": 11,
    }
    assert state["models"]["blind:fixture-gemini"]["status"] == "unavailable"
    assert state["models"]["fixture-router"]["scored"] == 14
    attempts = read_jsonl(results / "attempts.jsonl")
    assert sum(attempt["model_id"] == "fixture-gemini" for attempt in attempts) == 6
    cache = results / "response_cache.jsonl"
    saved = cache.read_text(encoding="utf-8")
    assert router_key not in saved and gemini_key not in saved and "\u2014" not in saved
    assert "[credential redacted]\u2014उ" in read_jsonl(cache)[0]["result"]["raw_response"]


def test_live_without_configuration_has_no_requests(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("GEMINI_API_KEY", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    tasks = tmp_path / "tasks.jsonl"
    tasks.write_text("", encoding="utf-8")
    config = load_config().model_copy(update={"models": {}, "blind_model": None})
    status = runner.run_live_evaluation(tasks, tmp_path, config)
    assert status["status"] == "pending"
    assert len(status["issues"]) == 2
    assert status["models"] == {}
    assert not (tmp_path / "attempts.jsonl").exists()


def test_best_guess_has_separate_budget_and_reuses_cache(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    config = load_config(n_maps=4, n_tasks=14).model_copy(update={
        "models": {"anthropic": ["fixture-model"]}, "blind_model": "fixture-model", "max_calls_per_model": 16,
        "max_best_guess_calls": 7,
    })
    dataset, results = tmp_path / "dataset", tmp_path / "results"
    generate(config, dataset)
    tasks_path = dataset / "tasks.jsonl"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fixture key")
    monkeypatch.setattr(RateLimiter, "wait", lambda _limiter: None)
    families = set()

    class GuessAdapter:
        def complete(self, prompt: str, image: bytes | None, task: Task) -> Reply:
            assert image is None and "image is unavailable" in prompt and "best guess" in prompt
            families.add(task.family)
            return Reply(f"ANSWER: {task.answer}")

    original_adapter = runner.adapter_for
    monkeypatch.setattr(runner, "adapter_for", lambda provider, model, settings: (
        GuessAdapter() if provider == "anthropic" else original_adapter(provider, model, settings)))
    with exclusive_run(results):
        cache = Cache(results)
        for mode in ["vision"] * 8 + ["blind"] * 8:
            assert cache.start_attempt("anthropic", "fixture-model", 16, "earlier task", mode)
    baseline = run_baselines(tasks_path, results, config, best_guess=True)
    assert baseline["blind_guess"]["status"] == "partial"
    assert baseline["blind_guess"]["scored"] == 7
    assert len(families) == 7
    with exclusive_run(results):
        cache = Cache(results)
        assert not cache.start_attempt("anthropic", "fixture-model", 7, "extra task", "blind_guess")
        assert not cache.start_attempt("anthropic", "fixture-model", 16, "extra task", "vision")
    config = config.model_copy(update={"max_best_guess_calls": 14})
    for _ in range(2):
        baseline = run_baselines(tasks_path, results, config, best_guess=True)
        assert baseline["blind_guess"]["status"] == "complete"
        assert baseline["blind_guess"]["scored"] == 14
    attempts = read_jsonl(results / "attempts.jsonl")
    assert sum(row["mode"] == "blind_guess" for row in attempts) == 14
