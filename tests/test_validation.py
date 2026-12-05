from pathlib import Path

import pytest

from nakshabench.config import Config, load_config
from nakshabench.generate import pipeline
from nakshabench.generate.pipeline import generate, validate
from nakshabench.io import read_jsonl


def test_full_dataset(tmp_path: Path) -> None:
    config = load_config()
    out = tmp_path / "benchmark with spaces"
    summary = generate(config, out)
    repeated = validate(out, config, repeat=True)
    assert repeated["determinism"]["status"] == "pass"
    assert repeated["dedupe"]["status"] == "pass"
    assert summary["accepted"] == config.n_tasks == 192 and summary["maps"] == 36
    assert summary["balance"]["direction_distinct_naive"] >= 30
    assert (summary["accepted"] + summary["quality_rejections"]["total"]
            + summary["passed_not_sampled"] + summary["never_sampled"]) == summary["candidates"]
    for group in ("passed_not_sampled", "never_sampled"):
        records = read_jsonl(out / "validation" / f"{group}.jsonl")
        assert len(records) == summary[group]
        assert all("reason" not in record for record in records)
    assert summary["verifier_agreement"]["accepted_agreed"] == summary["accepted"]
    assert summary["render_qa"]["accepted_passed"] == summary["accepted"]
    assert 0 <= summary["verifier_agreement"]["disagreed"] <= 5
    cases = summary["verifier_agreement"]["disagreement_cases"]
    assert len(cases) == summary["verifier_agreement"]["disagreed"]
    assert {case["task_id"] for case in cases} == {
        row["task_id"] for row in read_jsonl(out / "validation" / "rejections.jsonl")
        if row["reason"] == "verifier_mismatch"
    }
    tasks = read_jsonl(out / "tasks.jsonl")
    assert all(set(task["plot_ids"]) <= set(task["visible_labels"]) for task in tasks)


def test_generation_preserves_previous_dataset_on_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    out = tmp_path / "published"
    out.mkdir()
    previous = out / "tasks.jsonl"
    previous.write_text("previous\n", encoding="utf-8")

    def fail(_config: Config, staged: Path) -> dict:
        staged.mkdir()
        (staged / "tasks.jsonl").write_text("partial\n", encoding="utf-8")
        raise RuntimeError("simulated validation failure")

    monkeypatch.setattr(pipeline, "_generate", fail)
    with pytest.raises(RuntimeError, match="simulated validation failure"):
        pipeline.generate(load_config(), out)
    assert previous.read_text(encoding="utf-8") == "previous\n"
