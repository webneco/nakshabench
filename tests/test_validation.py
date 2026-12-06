from pathlib import Path

import pytest
from PIL import Image

from nakshabench.config import Config, load_config
from nakshabench.generate import pipeline
from nakshabench.generate.pipeline import generate, validate
from nakshabench.io import read_jsonl, write_json, write_jsonl
from nakshabench.qa.determinism import compare_datasets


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


def test_cross_platform_comparison(tmp_path: Path) -> None:
    first, second = tmp_path / "first", tmp_path / "second"
    for directory, compression, offset in ((first, 1, 1.0000001), (second, 9, 1.0000002)):
        write_jsonl(directory / "tasks.jsonl", [{"task_id": "one", "answer": 4}])
        write_json(directory / "metadata" / "map.json", {"transform": [[offset]]})
        (directory / "images").mkdir()
        Image.new("RGB", (20, 20), "red").save(directory / "images" / "map.png", compress_level=compression)
    assert (first / "images" / "map.png").read_bytes() != (second / "images" / "map.png").read_bytes()
    assert compare_datasets(first, second)["tasks"] == 1
    write_json(second / "metadata" / "map.json", {"transform": [[1.000002]]})
    with pytest.raises(ValueError, match="metadata differs"):
        compare_datasets(first, second)
    Image.new("RGB", (20, 20), "blue").save(second / "images" / "map.png")
    with pytest.raises(ValueError, match="decoded pixels differ"):
        compare_datasets(first, second)
