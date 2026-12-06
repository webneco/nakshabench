"""Detection rates for controlled data and source faults."""
import os
from pathlib import Path

import pytest

from nakshabench.config import load_config
from nakshabench.io import read_json
from nakshabench.qa.guarantees import map_guarantee_issues
from nakshabench.qa.mutation import CHILD_ENV, run_code_mutations, run_data_mutations
from nakshabench.schemas import RenderMetadata, Scene

ROOT = Path(__file__).resolve().parents[1]
DATA_TYPES = {
    "wrong_answer_key", "off_by_one_integer", "swapped_plot_labels", "label_box_outside",
    "symbol_moved", "plot_reassigned_block", "scale_bar_length", "north_rotation", "area_vertex",
}


@pytest.mark.skipif(os.environ.get(CHILD_ENV) == "1", reason="Nested mutation run")
def test_frozen_maps_meet_render_guarantees() -> None:
    for path in sorted((ROOT / "data" / "scenes").glob("*.json")):
        scene = Scene.model_validate(read_json(path))
        metadata = RenderMetadata.model_validate(read_json(ROOT / "data" / "metadata" / path.name))
        image = ROOT / "data" / "images" / f"{scene.map_id}.png"
        assert map_guarantee_issues(scene, metadata, image) == [], scene.map_id


@pytest.mark.skipif(os.environ.get(CHILD_ENV) == "1", reason="Nested mutation run")
def test_data_mutations_are_fully_detected() -> None:
    report = run_data_mutations(ROOT / "data", load_config())
    assert set(report["by_type"]) == DATA_TYPES
    assert report["overall"]["survived"] == 0
    assert report["overall"]["equivalent_excluded"] == 0
    assert report["overall"]["detection_rate"] == 1
    assert all(row["detection_rate"] == 1 and row["survived"] == 0 for row in report["by_type"].values())


@pytest.mark.skipif(os.environ.get(CHILD_ENV) == "1", reason="Nested mutation run")
def test_code_mutations_are_fully_detected() -> None:
    report = run_code_mutations(ROOT)
    assert report["overall"]["mutants"] >= 6
    assert report["overall"]["survived"] == 0
    assert report["overall"]["equivalent_excluded"] == 0
    assert report["overall"]["detection_rate"] == 1
    assert all(row["outcome"] == "detected" and row["failed_tests"] for row in report["mutants"])
