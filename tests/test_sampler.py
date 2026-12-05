from collections import Counter

from nakshabench.config import load_config
from nakshabench.schemas import Task
from nakshabench.tasks import FAMILIES
from nakshabench.tasks.sampler import coverage, levels, map_plan, select_tasks


def test_fractional_plan_and_family_coverage() -> None:
    config = load_config()
    plan = map_plan(config)
    assert plan == map_plan(config)
    for field in levels(config):
        counts = Counter(getattr(knobs, field) for knobs in plan)
        assert max(counts.values()) - min(counts.values()) <= 1
    pool = []
    for index, knobs in enumerate(plan, 1):
        map_id = f"map-{index:03}"
        for family in FAMILIES:
            for answer in ("ABCD" if family == "scale_length" else (1, 2)):
                if family == "road_access":
                    answer = "yes" if answer == 1 else "no"
                probe = family == "direction" and knobs.rotation == "rotated"
                plots = [100 + answer, answer] if family == "direction" else [1, 2]
                pool.append(Task(task_id=f"{map_id}-{family}-{answer}", map_id=map_id, family=family,
                                 image_path="unused.png", scene_path="unused.json", question="Placeholder?",
                                 answer_type="choice", answer=answer, knobs=knobs, difficulty_score=0.,
                                 generator_version="1.0", seed=index, plot_ids=plots,
                                 naive_answer=3 - answer if probe else None, visible_labels=[1, 2]))
    chosen = select_tasks(pool, config)
    assert len(chosen) == config.n_tasks
    assert all(count > 0 for family in coverage(chosen, config).values() for knob in family.values()
               for count in knob.values())
    assert len({task.map_id for task in chosen}) == config.n_maps
    probes = [task for task in chosen if task.is_north_probe]
    assert len(probes) >= 30
    assert len({(task.map_id, task.plot_ids[0]) for task in probes}) == len(probes)
    assert max(Counter(task.map_id for task in probes).values()) <= 4
