"""Deliberate data and source faults used to prove the validators fire."""
from collections import defaultdict
from copy import deepcopy
from math import ceil
from pathlib import Path
from shutil import copytree
from tempfile import TemporaryDirectory

from nakshabench.config import Config
from nakshabench.io import read_json, read_jsonl
from nakshabench.qa.checks import label_checks, symbol_failures
from nakshabench.qa.guarantees import map_guarantee_issues
from nakshabench.qa.replay import render_issues
from nakshabench.qa.test_run import run_tests
from nakshabench.schemas import RenderMetadata, Scene, Task
from nakshabench.verifier import Verifier
from nakshabench.verifier.geometry import area_centroid, interior

CHILD_ENV = "NAKSHABENCH_MUTATION_CHILD"
SKIP_COPY = {
    ".git", ".venv", ".venv312", "work", "__pycache__", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", ".cache", "runs", "out", "build", "dist", "nakshabench.egg-info", ".env",
}
CODE_MUTANTS = (
    {
        "id": "area_compare_reversed",
        "type": "area_compare_reversed",
        "file": "nakshabench/verifier/__init__.py",
        "old": 'return max((self.moments[key][0], self.plots[key]["label"]) for key in ids)[1], None',
        "new": 'return min((self.moments[key][0], self.plots[key]["label"]) for key in ids)[1], None',
        "expect": "test_area_comparison_returns_larger_plot",
        "explanation": "Area comparison returns the label of the smaller plot.",
    },
    {
        "id": "adjacency_corner_touch",
        "type": "adjacency_corner_touch",
        "file": "nakshabench/verifier/geometry.py",
        "old": "maximum - minimum > tolerance",
        "new": "maximum - minimum >= 0",
        "expect": "test_corner_touch_is_not_shared_edge",
        "explanation": "A corner touch counts as a shared edge because the positive-length requirement is removed.",
    },
    {
        "id": "direction_ignores_rotation",
        "type": "direction_ignores_rotation",
        "file": "nakshabench/verifier/__init__.py",
        "old": 'naive = self._direction(anchor, angles, compass + self.scene["rotation"]) if self.scene["rotation"] else None',
        "new": 'naive = self._direction(anchor, angles, compass) if self.scene["rotation"] else None',
        "expect": "test_direction_naive_uses_rotation",
        "explanation": "The page-up direction ignores scene rotation and repeats the true-north neighbour.",
    },
    {
        "id": "block_count_off_by_one",
        "type": "block_count_off_by_one",
        "file": "nakshabench/verifier/__init__.py",
        "old": "return (len(members) if members == set(ids) else None), None",
        "new": "return (len(members) + 1 if members == set(ids) else None), None",
        "expect": "test_block_count_matches_members",
        "explanation": "Block counting adds one to the number of plots whose interiors lie in the block.",
    },
    {
        "id": "label_inside_plot_skipped",
        "type": "label_inside_plot_skipped",
        "file": "nakshabench/qa/checks.py",
        "old": 'if not geometry.covers(bounds.buffer(config.label_margin_px - .001, join_style="mitre")):',
        "new": 'if False and not geometry.covers(bounds.buffer(config.label_margin_px - .001, join_style="mitre")):',
        "expect": "test_label_box_must_lie_inside_plot",
        "explanation": "Render QA no longer rejects a label box that sits outside its plot polygon.",
    },
    {
        "id": "shared_edge_wrong_tolerance",
        "type": "shared_edge_wrong_tolerance",
        "file": "nakshabench/verifier/__init__.py",
        "old": 'self.tolerance = float(config["grid_m"])',
        "new": "self.tolerance = 1e-8",
        "expect": "test_shared_edge_uses_grid_tolerance",
        "explanation": "Shared-edge overlap uses 1e-8 m instead of the 0.01 m scene grid.",
    },
)


def _first(tasks: list[dict], family: str) -> dict:
    return next(task for task in tasks if task["family"] == family)


def _load_maps(dataset: Path, tasks: list[dict]) -> dict[str, dict]:
    maps = {}
    for task in tasks:
        map_id = task["map_id"]
        if map_id not in maps:
            maps[map_id] = {
                "scene": read_json(dataset / "scenes" / f"{map_id}.json"),
                "metadata": read_json(dataset / "metadata" / f"{map_id}.json"),
                "image": dataset / "images" / f"{map_id}.png",
            }
    return maps


def _judge(scene: dict, metadata: dict, task: dict, image: Path, config: Config) -> dict:
    scene_model = Scene.model_validate(scene)
    metadata_model = RenderMetadata.model_validate(metadata)
    task_model = Task.model_validate(task)
    answer, naive = Verifier(scene, config.model_dump()).recompute(task)
    issues = render_issues(task_model, label_checks(scene_model, metadata_model, config),
                           symbol_failures(scene_model, metadata_model))
    issues += map_guarantee_issues(scene_model, metadata_model, image)
    matched = (answer, naive) == (task_model.answer, task_model.naive_answer)
    return {"answer": answer, "naive": naive, "issues": issues, "matched": matched and not issues}


def _outcome(before: dict, after: dict, original: dict, mutated: dict) -> str:
    if not before["matched"]:
        raise RuntimeError(f"Unmutated task {original['task_id']} is already rejected: {before}")
    key_changed = (original["answer"], original.get("naive_answer")) != (mutated["answer"], mutated.get("naive_answer"))
    geometry_changed = (before["answer"], before["naive"]) != (after["answer"], after["naive"])
    guarantee_changed = before["issues"] != after["issues"]
    if not after["matched"]:
        return "detected"
    if key_changed or geometry_changed or guarantee_changed:
        return "survived"
    return "equivalent"


def _flip_area_vertex(polygon: list, other_area: float, ratio: float) -> list:
    """Move one outer-ring vertex outward until this plot is larger by ``ratio``."""
    holes = polygon[1:]
    ring = [[float(point[0]), float(point[1])] for point in polygon[0]]
    count = len(ring) - 1
    center_x = sum(point[0] for point in ring[:count]) / count
    center_y = sum(point[1] for point in ring[:count]) / count
    for index in range(count):
        base_x, base_y = ring[index]
        delta_x, delta_y = base_x - center_x, base_y - center_y
        if delta_x == 0 and delta_y == 0:
            delta_x = 1.0
        for step in range(1, 40):
            trial = [point[:] for point in ring]
            trial[index] = [base_x + delta_x * step, base_y + delta_y * step]
            trial[-1] = trial[0][:]
            area, _ = area_centroid([trial, *holes])
            if area > other_area * ratio:
                return [trial, *[[[float(point[0]), float(point[1])] for point in hole] for hole in holes]]
    raise RuntimeError("No single vertex movement flipped the area comparison")


def _bundle(task: dict, maps: dict[str, dict]) -> tuple[dict, dict, Path]:
    record = maps[task["map_id"]]
    return deepcopy(record["scene"]), deepcopy(record["metadata"]), record["image"]


def _score(mutant_type: str, original: dict, mutated_task: dict, scene: dict, metadata: dict,
           image: Path, maps: dict[str, dict], config: Config, description: str) -> dict:
    baseline_scene, baseline_metadata, baseline_image = _bundle(original, maps)
    before = _judge(baseline_scene, baseline_metadata, original, baseline_image, config)
    after = _judge(scene, metadata, mutated_task, image, config)
    outcome = _outcome(before, after, original, mutated_task)
    if outcome == "detected" and (before["answer"], before["naive"]) != (after["answer"], after["naive"]):
        change = f"verifier answer changed from {before['answer']!r} to {after['answer']!r}"
    elif outcome == "detected" and after["issues"]:
        change = "render QA reported " + ", ".join(after["issues"])
    elif outcome == "detected":
        change = f"the recorded answer {mutated_task['answer']!r} no longer matches verifier answer {after['answer']!r}"
    elif outcome == "equivalent":
        change = "the edit changes no answer and breaks no checked guarantee"
    else:
        change = (f"the validator still accepted it (answer {after['answer']!r}, issues {after['issues']})")
    return {
        "id": f"{mutant_type}:{original['task_id']}",
        "type": mutant_type,
        "task_id": original["task_id"],
        "outcome": outcome,
        "explanation": f"{description} {change}.",
        "before_answer": before["answer"],
        "after_answer": after["answer"],
        "issues": after["issues"],
    }


def _data_mutants(tasks: list[dict], maps: dict[str, dict], config: Config) -> list[dict]:
    """Build the controlled corruptions. Each starts from an accepted task."""
    road = _first(tasks, "road_access")
    wrong = deepcopy(road)
    wrong["answer"] = "no" if wrong["answer"] == "yes" else "yes"
    adjacent = _first(tasks, "adjacency_count")
    adjacency = deepcopy(adjacent)
    adjacency["answer"] = int(adjacency["answer"]) + 1
    block_task = _first(tasks, "block_count")
    counted = deepcopy(block_task)
    counted["answer"] = int(counted["answer"]) + 1
    compared = _first(tasks, "area_compare")
    labelled = _first(tasks, "label_symbol")
    directed = _first(tasks, "direction")
    measured = _first(tasks, "scale_length")

    def swapped_scene() -> tuple[dict, dict, Path]:
        scene, metadata, image = _bundle(compared, maps)
        first, second = compared["plot_ids"]
        plots = {plot["id"]: plot for plot in scene["plots"]}
        plots[first]["label"], plots[second]["label"] = plots[second]["label"], plots[first]["label"]
        return scene, metadata, image

    def outside_label() -> tuple[dict, dict, Path]:
        scene, metadata, image = _bundle(labelled, maps)
        metadata["label_boxes"][str(labelled["plot_ids"][0])] = [-1000, -1000, -980, -980]
        return scene, metadata, image

    def moved_symbol() -> tuple[dict, dict, Path]:
        scene, metadata, image = _bundle(labelled, maps)
        symbol = next(item for item in scene["symbols"] if item["kind"] == labelled["target"])
        other = next(plot for plot in scene["plots"] if plot["id"] != symbol["plot_id"])
        _, centroid = area_centroid(other["polygon"])
        point = interior(other["polygon"], centroid)
        symbol["plot_id"] = other["id"]
        symbol["point"] = [float(point[0]), float(point[1])]
        return scene, metadata, image

    def reassigned_plot() -> tuple[dict, dict, Path]:
        scene, metadata, image = _bundle(block_task, maps)
        original = _judge(scene, metadata, block_task, image, config)
        target = next(block for block in scene["blocks"] if block["id"] == block_task["target"])
        destination = next(block for block in scene["blocks"] if block["id"] != target["id"])
        verifier = Verifier(scene, config.model_dump())
        for removed in block_task["plot_ids"]:
            kept = next(plot_id for plot_id in block_task["plot_ids"] if plot_id != removed)
            point = verifier.moments[kept][1]
            trial = deepcopy(scene)
            blocks = {block["id"]: block for block in trial["blocks"]}
            blocks[target["id"]]["polygon"] = [[
                [point[0] - 0.2, point[1] - 0.2], [point[0] + 0.2, point[1] - 0.2],
                [point[0] + 0.2, point[1] + 0.2], [point[0] - 0.2, point[1] + 0.2],
                [point[0] - 0.2, point[1] - 0.2],
            ]]
            blocks[target["id"]]["members"] = [kept]
            blocks[destination["id"]]["members"] = [*blocks[destination["id"]]["members"], removed]
            plots = {plot["id"]: plot for plot in trial["plots"]}
            plots[removed]["block"] = destination["id"]
            if _judge(trial, metadata, block_task, image, config)["answer"] != original["answer"]:
                return trial, metadata, image
        raise RuntimeError(f"Reassigning a plot did not change {block_task['task_id']}")

    def scaled_bar() -> tuple[dict, dict, Path]:
        scene, metadata, image = _bundle(measured, maps)
        current = int(scene["scale_m"])
        scene["scale_m"] = current + max(1, ceil(current * 0.25))
        return scene, metadata, image

    def rotated_north() -> tuple[dict, dict, Path]:
        scene, metadata, image = _bundle(directed, maps)
        scene["rotation"] = float(scene["rotation"]) + 90.0
        return scene, metadata, image

    def flipped_area() -> tuple[dict, dict, Path]:
        scene, metadata, image = _bundle(compared, maps)
        verifier = Verifier(scene, config.model_dump())
        first, second = compared["plot_ids"]
        small, large = (first, second) if verifier.moments[first][0] < verifier.moments[second][0] else (second, first)
        plots = {plot["id"]: plot for plot in scene["plots"]}
        plots[small]["polygon"] = _flip_area_vertex(
            plots[small]["polygon"], verifier.moments[large][0], config.area_ratio)
        return scene, metadata, image

    catalog = [
        ("wrong_answer_key", road, wrong,
         "The recorded answer is replaced by the other valid yes or no value.", lambda: _bundle(road, maps)),
        ("off_by_one_integer", adjacent, adjacency,
         "The adjacency count answer is one higher than the verified count.", lambda: _bundle(adjacent, maps)),
        ("off_by_one_integer", block_task, counted,
         "The block count answer is one higher than the verified count.", lambda: _bundle(block_task, maps)),
        ("swapped_plot_labels", compared, compared,
         "The labels of the two compared plots are exchanged in the scene.", swapped_scene),
        ("label_box_outside", labelled, labelled,
         "The referenced plot's label box is moved outside every plot polygon.", outside_label),
        ("symbol_moved", labelled, labelled,
         "The symbol point is moved into a different host plot.", moved_symbol),
        ("plot_reassigned_block", block_task, block_task,
         "One member is recorded on another block and the original block polygon no longer contains it.",
         reassigned_plot),
        ("scale_bar_length", measured, measured,
         "scene.scale_m is increased by at least 25 percent.", scaled_bar),
        ("north_rotation", directed, directed,
         "scene.rotation is increased by 90 degrees.", rotated_north),
        ("area_vertex", compared, compared,
         "One outer-ring vertex of the smaller plot is moved outward until that plot is larger.", flipped_area),
    ]
    rows = []
    for mutant_type, original, mutated_task, description, build in catalog:
        scene, metadata, image = build()
        rows.append(_score(mutant_type, original, mutated_task, scene, metadata, image, maps, config, description))
    return rows


def _summarize(rows: list[dict]) -> dict:
    by_type: dict[str, dict] = {}
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        grouped[row["type"]].append(row)
    for name, group in grouped.items():
        by_type[name] = _counts(group)
    return {"overall": _counts(rows), "by_type": by_type, "mutants": rows}


def _counts(rows: list[dict]) -> dict:
    equivalent = sum(row["outcome"] == "equivalent" for row in rows)
    detected = sum(row["outcome"] == "detected" for row in rows)
    survived = sum(row["outcome"] == "survived" for row in rows)
    eligible = len(rows) - equivalent
    return {
        "mutants": len(rows),
        "detected": detected,
        "survived": survived,
        "equivalent_excluded": equivalent,
        "detection_rate": (detected / eligible) if eligible else None,
    }


def run_data_mutations(dataset: Path, config: Config) -> dict:
    tasks = read_jsonl(dataset / "tasks.jsonl")
    return _summarize(_data_mutants(tasks, _load_maps(dataset, tasks), config))


def _ignore_copy(directory: str, names: list[str]) -> set[str]:
    parent = Path(directory).name
    skipped = {name for name in names if name in SKIP_COPY or name.endswith(".egg-info")}
    if parent == "validation":
        skipped.update(name for name in names if name in {"logs", "run_metrics.json"})
    if parent == "reports" and "human_audit.html" in names:
        skipped.add("human_audit.html")
    return skipped


def _replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise RuntimeError(f"{path.name} contains the mutation target {count} times")
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")


def run_code_mutations(root: Path) -> dict:
    """Apply one source fault at a time and require the intended guard test to fail.

    Pytest stops at the first failure. The child process sets NAKSHABENCH_MUTATION_CHILD
    so this driver does not invoke itself from the copied suite.
    """
    root = root.resolve()
    rows = []
    for spec in CODE_MUTANTS:
        with TemporaryDirectory(prefix="nakshabench-mutant-", ignore_cleanup_errors=True) as temporary:
            copy = Path(temporary) / "repo"
            copytree(root, copy, ignore=_ignore_copy, dirs_exist_ok=False)
            _replace_once(copy / spec["file"], spec["old"], spec["new"])
            code, tests, _output = run_tests(
                copy, copy / "mutant-junit.xml", first_failure=True, pythonpath=copy,
                extra_env={CHILD_ENV: "1"},
            )
        names = tests["failed_tests"] + tests["error_tests"]
        found = [name for name in names if spec["expect"] in name]
        outcome = "detected" if found else "survived"
        detail = found[0] if found else (names[0] if names else f"pytest exited {code} without a failing test")
        rows.append({
            "id": spec["id"],
            "type": spec["type"],
            "file": spec["file"],
            "outcome": outcome,
            "failed_tests": names,
            "explanation": f"{spec['explanation']} Guard result: {detail}.",
        })
    return _summarize(rows)


def run_mutations(root: Path, dataset: Path, config: Config) -> dict:
    parts = {"data": run_data_mutations(dataset, config), "code": run_code_mutations(root)}
    survived = sum(part["overall"]["survived"] for part in parts.values())
    eligible = [part["overall"]["detection_rate"] == 1 for part in parts.values()]
    return {"status": "pass" if survived == 0 and all(eligible) else "fail", "parts": parts}
