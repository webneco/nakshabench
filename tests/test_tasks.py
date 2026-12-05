from pathlib import Path

from nakshabench.config import load_config
from nakshabench.generate.geometry import generate_scene
from nakshabench.render.map_image import render_scene
from nakshabench.schemas import Knobs, Task
from nakshabench.tasks import FAMILIES
from nakshabench.tasks.common import Context


def test_task_families(tmp_path: Path) -> None:
    config = load_config()
    knobs = Knobs(plot_count_tier="medium", label_px_tier="small", rotation="rotated",
                  degradation=1, script="devanagari")
    scene = generate_scene("tasks", config.seed + 5, knobs, config)
    metadata = render_scene(scene, config, tmp_path / "map.png")
    context = Context(scene, metadata, config)
    generated = {family: [item for item in factory(context) if isinstance(item, Task)]
                 for family, factory in FAMILIES.items()}
    assert all(generated.values()), [family for family, tasks in generated.items() if not tasks]
    for task in (task for tasks in generated.values() for task in tasks):
        assert "Devanagari numerals." in task.question
        assert "Reply with only" in task.question
        if task.choices:
            assert len(set(task.choices.values())) == 4
            assert task.answer in task.choices
