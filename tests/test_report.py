from pathlib import Path

import pytest

from nakshabench.config import load_config
from nakshabench.evaluate.baselines import run_baselines
from nakshabench.evaluate.runner import run_evaluation, selected_models
from nakshabench.generate.pipeline import generate
from nakshabench.report.build import build_report, wilson


def test_wilson() -> None:
    assert wilson(180, 180) == pytest.approx((.9791, 1.), abs=.0001)
    assert wilson(1, 2) == pytest.approx((.09453, .90547), abs=.0001)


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
    assert "data:image/jpeg;base64," in page
    assert "Live model failure examples are pending." in page
    assert "Complete validation record" in page
    assert "Quality rejections by reason" in page
    assert "Passed all checks but not sampled" in summary
    assert "Candidates never sampled" in summary
