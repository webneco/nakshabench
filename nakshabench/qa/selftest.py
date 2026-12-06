"""Offline judge acceptance check over the frozen benchmark and recorded runs."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from nakshabench.config import load_config
from nakshabench.evaluate.baselines import run_baselines
from nakshabench.evaluate.runner import run_evaluation, selected_models
from nakshabench.generate.pipeline import generate
from nakshabench.io import write_json
from nakshabench.qa.evidence import recorded_usage
from nakshabench.qa.replay import replay_tasks, verify_reproduction
from nakshabench.qa.test_run import run_tests
from nakshabench.report.build import build_report


def _evidence_metrics(metrics: dict) -> dict:
    usage = metrics.get("recorded_usage") or {}
    replay = metrics.get("replay") or {}
    tests = metrics.get("pytest") or {}
    checked = replay.get("checked") or 0
    hash_stage = (metrics.get("stages") or {}).get("Frozen SHA-256") or {}
    return {
        "selftest_api_calls": 0,
        "status": metrics.get("status"),
        "stages": metrics.get("stages") or {},
        "models": usage.get("models") or {},
        "api_calls": usage.get("api_calls"),
        "cached_calls": usage.get("cached_calls"),
        "cost_note": usage.get("cost_note"),
        "usage_note": usage.get("usage_note"),
        "tasks_generated": (metrics.get("generated") or {}).get("tasks"),
        "verifier_agreement": {"agreed": replay.get("verifier_agreed"), "checked": checked} if replay else None,
        "qa_pass_rate": (replay["render_passed"] / checked) if checked else None,
        "mutation": metrics.get("mutations") or {},
        "hash_check": {"status": hash_stage.get("status"), "files": metrics.get("frozen_hashes")},
        "tests": {key: tests.get(key) for key in ("passed", "failed", "errors", "skipped", "total")},
    }


def run_selftest(root: Path, evidence: Path | None = None) -> bool:
    root = root.resolve()
    config = load_config(root / "config" / "default.yaml")
    metrics = {"stages": {}, "recorded_usage": recorded_usage(root / "results", config), "selftest_api_calls": 0}
    log = []

    def emit(message: str) -> None:
        log.append(message)
        print(message, flush=True)

    with TemporaryDirectory(prefix="nakshabench selftest ") as temporary:
        scratch = Path(temporary)
        dataset = scratch / "data"

        def generate_stage() -> str:
            generated = generate(config, dataset)
            metrics["generated"] = {"tasks": generated["accepted"], "maps": generated["maps"], "seed": generated["seed"]}
            if generated["accepted"] != config.n_tasks or generated["maps"] != config.n_maps:
                raise ValueError("The generated task or map count differs from the configured benchmark")
            return f'{generated["accepted"]} tasks on {generated["maps"]} maps'

        def hash_stage() -> str:
            metrics["frozen_hashes"] = verify_reproduction(root / "data", dataset)
            return f'{metrics["frozen_hashes"]} matching SHA-256 hashes'

        def replay_stage() -> str:
            result = replay_tasks(dataset, config)
            metrics["replay"] = result
            if result["checked"] != config.n_tasks or result["failures"]:
                raise ValueError(f'Accepted task replay failed: {result["failures"]}')
            return (f'verifier {result["verifier_agreed"]}/{result["checked"]}, '
                    f'render QA {result["render_passed"]}/{result["checked"]}')

        def mutation_stage() -> str:
            from nakshabench.qa.mutation import run_mutations

            report = run_mutations(root, dataset, config)
            if evidence is not None:
                write_json(evidence / "mutation_report.json", report)
            metrics["mutations"] = {name: section["overall"] for name, section in report["parts"].items()}
            if report["status"] != "pass":
                raise ValueError(f'Mutation run failed: {report["parts"]}')
            return ", ".join(f"{name} {row['detected']}/{row['mutants'] - row['equivalent_excluded']} detected"
                             for name, row in metrics["mutations"].items())

        def mock_stage() -> str:
            path = dataset / "tasks.jsonl"
            results = scratch / "results"
            index = run_evaluation(path, results, config, selected_models(config, "mock"))
            baselines = run_baselines(path, results, config, blind=False)
            oracle, random = index["models"]["oracle"], index["models"]["random"]
            if oracle["correct"] != config.n_tasks or any(row["call_errors"] for row in (oracle, random)):
                raise ValueError("Mock evaluation failed the oracle or random checks")
            metrics["mock"] = {"oracle_correct": oracle["correct"], "random_correct": random["correct"],
                               "random_support_valid": baselines["chance"]["random_support_valid"], "tasks": config.n_tasks}
            return f'oracle {oracle["correct"]}/{oracle["total"]}, random {random["correct"]}/{random["total"]}'

        def report_stage() -> str:
            reports = scratch / "reports"
            build_report(dataset / "tasks.jsonl", root / "results", root / "validation", reports, config)
            names = ("report.html", "summary.md", "metrics.json")
            different = [name for name in names if (reports / name).read_bytes() != (root / "reports" / name).read_bytes()]
            if different:
                raise ValueError(f"Reports differ from the committed Docker reference: {', '.join(different)}")
            metrics["report_files_matched"] = len(names)
            return f"{len(names)} identical files from recorded results"

        def tests_stage() -> str:
            code, tests, output = run_tests(root, scratch / "pytest.xml")
            metrics["pytest"] = tests
            if evidence is not None:
                pytest_log = evidence / "logs" / "pytest.log"
                pytest_log.parent.mkdir(parents=True, exist_ok=True)
                pytest_log.write_text(output, encoding="utf-8", newline="\n")
            if code:
                emit(output.rstrip())
                raise ValueError(f"pytest exited with status {code}")
            return f'{tests["passed"]}/{tests["total"]} passed, {tests["skipped"]} skipped'

        stages = (("Generate benchmark", generate_stage), ("Frozen SHA-256", hash_stage),
                  ("Verifier and render QA", replay_stage), ("Mutation detection", mutation_stage),
                  ("Mock evaluation", mock_stage), ("Recorded-results report", report_stage), ("Pytest", tests_stage))
        passed = True
        for name, stage in stages:
            start = perf_counter()
            try:
                detail = stage()
                status = "PASS"
            except Exception as error:
                detail = str(error).replace("\u2013", "-").replace("\u2014", "-")
                status = "FAIL"
                passed = False
            duration = round(perf_counter() - start, 3)
            metrics["stages"][name] = {"status": status.lower(), "seconds": duration}
            emit(f"{status} {name} ({duration:.3f}s) | {detail}")
            if not passed:
                break
        metrics["status"] = "pass" if passed else "fail"
        evidence_metrics = _evidence_metrics(metrics)
        emit("\nSelftest summary")
        for name, result in metrics["stages"].items():
            emit(f"{name}: {result['status'].upper()}, {result['seconds']:.3f}s")
        replay = metrics.get("replay")
        if replay:
            emit(f'Tasks generated: {replay["checked"]}.')
            emit(f'Verifier agreement: {replay["verifier_agreed"]}/{replay["checked"]}.')
            emit(f'QA pass rate: {replay["render_passed"] / replay["checked"]:.1%}.')
        mutation = metrics.get("mutations") or {}
        if mutation:
            emit("Mutation detection: " + ", ".join(
                f"{name} {row['detected']}/{row['mutants'] - row['equivalent_excluded']} "
                f"({row['detection_rate']:.0%})"
                for name, row in mutation.items()))
        if metrics.get("frozen_hashes"):
            emit(f'Hash check: pass, {metrics["frozen_hashes"]} files.')
        tests = metrics.get("pytest")
        if tests:
            emit(f'Tests passed: {tests["passed"]}/{tests["total"]}.')
        emit("Wall time: " + ", ".join(f"{name} {row['seconds']:.3f}s" for name, row in metrics["stages"].items()) + ".")
        emit("PASS selftest | 0 API calls" if passed else "FAIL selftest")
        emit("METRICS_JSON " + json.dumps(evidence_metrics, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
        if evidence is not None:
            write_json(evidence / "run_metrics.json", evidence_metrics)
            log_path = evidence / "logs" / "selftest.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text("\n".join(log) + "\n", encoding="utf-8", newline="\n")
        return passed
