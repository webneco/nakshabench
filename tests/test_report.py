from pathlib import Path

import pytest

from nakshabench.config import load_config
from nakshabench.evaluate.baselines import run_baselines
from nakshabench.evaluate.runner import run_evaluation, selected_models
from nakshabench.generate.pipeline import generate
from nakshabench.io import read_json, read_jsonl, write_json, write_jsonl
from nakshabench.report.build import build_report, wilson
from nakshabench.report.metrics import difference_interval, intervals_separate, shared_vision_failures
from nakshabench.report.priors import answer_prior_audit
from nakshabench.schemas import Result, Task


def test_wilson() -> None:
    assert wilson(180, 180) == pytest.approx((.9791, 1.), abs=.0001)
    assert wilson(1, 2) == pytest.approx((.09453, .90547), abs=.0001)


def test_script_gap_score_interval() -> None:
    first = {"scored": 100, "accuracy": .7, "wilson_95": wilson(70, 100)}
    second = {"scored": 100, "accuracy": .8, "wilson_95": wilson(80, 100)}
    lower, upper = difference_interval(first, second)
    assert lower < -.1 < upper
    assert intervals_separate(first["wilson_95"], second["wilson_95"]) is False
    assert intervals_separate((.3, .4), (.5, .7)) is True
    assert difference_interval({"scored": 0}, second) is None


def test_offline_report(tmp_path: Path) -> None:
    config = load_config(n_maps=4, n_tasks=14)
    data = tmp_path / "dataset"
    generate(config, data)
    tasks = data / "tasks.jsonl"
    results = tmp_path / "evaluations"
    run_evaluation(tasks, results, config, selected_models(config, "mock"))
    run_baselines(tasks, results, config, blind=False)
    output = tmp_path / "reports"
    summary = build_report(tasks, results, tmp_path / "audit", output, config)
    assert "Human audit | Pending" in summary
    assert "100.0%" in summary
    page = (output / "report.html").read_text(encoding="utf-8")
    assert "data:image/png;base64," in page
    assert "data:image/jpeg;base64," not in page
    assert "Live model failure examples are pending." in page
    assert "Complete validation record" in page
    assert "Quality rejections by reason" in page
    assert "Passed all checks but not sampled" in summary
    assert "Candidates never sampled" in summary
    metrics = read_json(output / "metrics.json")
    assert metrics["models"]["oracle"]["overall"]["correct"] == 14
    assert metrics["live_failure_gallery"] == {"displayed": 0, "target": 12}
    assert "Accuracy by difficulty knob" in summary

    index = read_json(results / "index.json")
    fake_live = []
    for offset, task in enumerate(read_jsonl(tasks)):
        error = "HTTP failure" if offset == 12 else None
        correct = offset == 13
        fake_live.append({
            "task_id": task["task_id"], "model_id": "fixture-live", "provider": "gemini",
            "prompt_version": "v1", "raw_response": "" if error else "fixture response",
            "parsed_answer": task["answer"] if correct else None, "correct": correct,
            "error_type": "provider_error" if error else (None if correct else "parse_failure"),
            "latency_ms": 0., "error": error,
        })
    index["models"]["fixture-live"] = {"file": "fixture.jsonl", "provider": "gemini", "mode": "vision"}
    write_jsonl(results / "fixture.jsonl", fake_live)
    write_json(results / "index.json", index)
    summary = build_report(tasks, results, tmp_path / "audit", output, config)
    metrics = read_json(output / "metrics.json")
    assert metrics["live_failure_gallery"] == {"displayed": 12, "target": 12}
    assert metrics["models"]["fixture-live"]["overall"]["scored"] == 13
    assert metrics["accepted"] == 14
    assert metrics["matched_comparisons"]["fixture-live"]["random"]["paired_tasks"] == 13
    assert len({example["task_id"] for example in metrics["failure_examples"]}) == 12
    assert all(example["model"] == "fixture-live" for example in metrics["failure_examples"])
    assert "Devanagari minus Latin" in summary

    index["models"]["fixture-better"] = {**index["models"]["oracle"], "provider": "gemini"}
    index["models"]["blind:fixture-live"] = {**index["models"]["random"], "provider": "gemini", "mode": "blind"}
    index["models"]["blind_guess:fixture-live"] = {"file": "fixture.jsonl", "provider": "gemini", "mode": "blind_guess",
                                                 "dataset_total": 14, "total": 14, "call_budget": 220}
    write_json(results / "index.json", index)
    config = config.model_copy(update={"models": {"gemini": ["fixture-live", "fixture-better"]},
                                     "blind_model": "fixture-live"})
    summary = build_report(tasks, results, tmp_path / "audit", output, config)
    metrics = read_json(output / "metrics.json")
    paired = metrics["matched_comparisons"]["fixture-better"]["blind:fixture-live"]
    assert paired["paired_tasks"] == 14 and paired["vision"]["correct"] == 14
    assert any(family["strictly_improves"] is None for family in metrics["family_progression"].values())
    failures = metrics["detailed_failures"]["fixture-live"]
    assert failures["total"] == 12
    assert sum(failures["by_family"].values()) == 12
    for levels in failures["by_knob"].values():
        assert sum(level["failures"] for level in levels.values()) == 12
        assert sum(level["tasks"] for level in levels.values()) == 14
        assert all(level["rate"] == level["failures"] / level["tasks"] for level in levels.values() if level["tasks"])
    families = metrics["matched_blind_by_family"].values()
    assert sum(row["blind"]["scored"] for row in families) == 13
    assert sum(row["blind"]["parse_failures"] for row in families) == 12
    assert all(row["blind"]["wilson_95"] for row in families if row["blind"]["scored"])
    assert "Blind accuracy (95% Wilson CI)" in summary
    audit = metrics["answer_prior_audit"]
    assert "Answer-prior audit" in summary
    assert sum(row["total"] for row in audit["by_family"].values()) == 14
    for family, row in audit["by_family"].items():
        assert sum(entry["count"] for entry in row["distribution"]) == row["total"]
        if family in {"label_symbol", "direction"}:
            assert row["majority"] is None
            assert metrics["models"]["majority"]["by_family"][family]["scored"] == 0
        else:
            assert row["majority"]["correct"] == metrics["models"]["majority"]["by_family"][family]["correct"]
    area_tasks = [row for row in read_jsonl(tasks) if row["family"] == "area_compare"]
    assert audit["by_family"]["area_compare"]["majority"]["correct"] == sum(
        row["answer"] == row["plot_ids"][0] for row in area_tasks)
    assert audit["by_family"]["scale_length"]["analytical_chance"] == .5
    assert "50.0% (middle-rank pick)" in summary
    task = next(Task.model_validate(row) for row in read_jsonl(tasks) if row["family"] == "scale_length")
    shuffled = task.model_copy(update={"choices": {"A": 90, "B": 20, "C": 50, "D": 10}, "answer": "A"})
    assert answer_prior_audit([shuffled], config, {})["scale_length"]["counts_by_rank"] == {1: 0, 2: 0, 3: 0, 4: 1}
    assert answer_prior_audit([shuffled], config, {})["by_family"]["scale_length"]["analytical_chance"] == 0
    wrong = Result(task_id=task.task_id, model_id="fixture", provider="gemini", prompt_version="v1", raw_response="B",
                   parsed_answer="B", correct=False, error_type="other", latency_ms=0.)
    correct = wrong.model_copy(update={"parsed_answer": task.answer, "correct": True, "error_type": None})
    provider_error = wrong.model_copy(update={"error": "HTTP failure"})
    series = {name: {task.task_id: result} for name, result in (("one", wrong), ("two", wrong), ("three", correct),
                                                               ("four", provider_error))}
    cases = shared_vision_failures({task.task_id: task}, series)
    assert len(cases) == 1 and cases[0]["failed_models"] == ["one", "two"]
    assert cases[0]["model_answers"]["three"]["correct"]
