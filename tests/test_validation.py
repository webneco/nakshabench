from pathlib import Path

from nakshabench.config import load_config
from nakshabench.generate.pipeline import generate, validate
from nakshabench.io import read_jsonl


def test_full_dataset(tmp_path: Path) -> None:
    config = load_config()
    out = tmp_path / "benchmark with spaces"
    summary = generate(config, out)
    repeated = validate(out, config, repeat=True)
    assert repeated["determinism"]["status"] == "pass"
    assert repeated["dedupe"]["status"] == "pass"
    assert summary["accepted"] == 180 and summary["maps"] == 36
    assert summary["accepted"] + summary["rejected"] == summary["candidates"]
    assert summary["verifier_agreement"]["accepted_agreed"] == summary["accepted"]
    assert summary["render_qa"]["accepted_passed"] == summary["accepted"]
    assert 0 <= summary["verifier_agreement"]["disagreed"] <= 5
    tasks = read_jsonl(out / "tasks.jsonl")
    assert all(set(task["plot_ids"]) <= set(task["visible_labels"]) for task in tasks)
