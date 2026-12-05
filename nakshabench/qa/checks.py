"""Independent verification evidence and pixel-space eligibility."""
from collections import Counter
from hashlib import sha256
from pathlib import Path

import imagehash
import numpy as np
from PIL import Image
from shapely.geometry import box

from nakshabench.config import Config
from nakshabench.schemas import RenderMetadata, Scene, Task
from nakshabench.tasks.common import polygon
from nakshabench.tasks.sampler import coverage


def summarize_candidate_outcomes(summary: dict) -> dict:
    """Convert a legacy summary into the current disjoint candidate groups."""
    if "quality_rejections" in summary:
        return summary
    result = dict(summary)
    reasons = dict(result.pop("rejected_by_reason"))
    result.pop("rejected")
    result["passed_not_sampled"] = reasons.pop("stratified_not_selected", 0)
    result["never_sampled"] = reasons.pop("outside_oversample", 0)
    result["quality_rejections"] = {"total": sum(reasons.values()), "by_reason": reasons}
    return result


def label_checks(scene: Scene, metadata: RenderMetadata, config: Config) -> dict[int, str | None]:
    labels = {key: box(*extent) for key, extent in metadata.label_boxes.items()}
    symbols = {key: box(*extent) for key, extent in metadata.symbol_boxes.items()}
    legend = box(*metadata.legend_box)
    failed: dict[int, str | None] = {}
    for plot in scene.plots:
        key = plot.id
        failed[key] = None
        if key not in labels:
            failed[key] = "unlabelable_plot"
            continue
        bounds = labels[key]
        geometry = polygon(metadata.polygons[key])
        if not geometry.covers(bounds.buffer(config.label_margin_px - .001, join_style="mitre")):
            failed[key] = "qa_label_outside_plot"
        elif any(bounds.intersects(other) for label, other in labels.items() if label != key) or any(
            bounds.intersects(other) for other in [legend, *symbols.values()]
        ):
            failed[key] = "qa_label_overlap"
        elif metadata.label_sizes[key] < config.font_sizes[scene.knobs.label_px_tier][0]:
            failed[key] = "qa_label_font_too_small"
        elif metadata.dark_pixels[key] == 0:
            failed[key] = "qa_label_no_dark_pixels"
    return failed


def symbol_failures(scene: Scene, metadata: RenderMetadata) -> list[str]:
    failed = []
    for symbol in scene.symbols:
        host = polygon(metadata.polygons[symbol.plot_id])
        if not host.covers(box(*metadata.symbol_boxes[symbol.kind])):
            failed.append(symbol.kind)
    return failed


def file_manifest(root: Path) -> str:
    excluded = {"manifest.sha256", "run_info.json"}
    return "".join(f"{sha256(path.read_bytes()).hexdigest()}  {path.relative_to(root).as_posix()}\n"
                   for path in sorted(root.rglob("*")) if path.is_file() and path.name not in excluded)


def image_hash(path: Path) -> imagehash.ImageHash:
    with Image.open(path) as image:
        return imagehash.phash(image)


def summaries(tasks: list[Task], labels: list[int], areas: list[float], config: Config) -> dict:
    road = Counter(task.answer for task in tasks if task.family == "road_access")
    compare = [task for task in tasks if task.family == "area_compare"]
    scale = Counter(task.answer for task in tasks if task.family == "scale_length")
    first = sum(task.answer == task.plot_ids[0] for task in compare)
    direction = [task for task in tasks if task.family == "direction"]
    correlation = float(np.corrcoef(labels, areas)[0, 1]) if len(labels) > 1 else 0.
    by_batch: dict[int, Counter] = {}
    for task in tasks:
        if task.family == "road_access":
            batch = (int(task.map_id.rsplit("-", 1)[1]) - 1) // 6 + 1
            by_batch.setdefault(batch, Counter())[task.answer] += 1
    return {
        "family_counts": dict(Counter(task.family for task in tasks)),
        "family_by_knob": coverage(tasks, config),
        "road_access": {key: road[key] for key in ("yes", "no")},
        "road_access_by_batch": {str(key): dict(value) for key, value in by_batch.items()},
        "road_yes_rate": road["yes"] / max(1, road.total()),
        "scale_letters": {key: scale[key] for key in "ABCD"},
        "area_first_rate": first / max(1, len(compare)),
        "plot_label_area_pearson_r": correlation,
        "direction_rotated_rate": sum(task.knobs.rotation == "rotated" for task in direction) / max(1, len(direction)),
        "direction_distinct_naive": sum(task.is_north_probe for task in direction),
        "direction_distinct_naive_minimum": config.north_probe_minimum,
        "direction_distinct_naive_maps": len({task.map_id for task in direction if task.is_north_probe}),
        "integer_histograms": {family: dict(Counter(str(task.answer) for task in tasks if task.family == family))
                               for family in ("adjacency_count", "block_count")},
    }


def assert_quality(statistics: dict, config: Config) -> None:
    if abs(statistics["plot_label_area_pearson_r"]) >= config.max_label_area_correlation and config.n_maps >= 12:
        raise ValueError("Plot-label value correlates with area above the configured threshold")
    if not config.full_design:
        return
    for key in ("area_first_rate", "road_yes_rate"):
        if not config.balance_min <= statistics[key] <= 1 - config.balance_min:
            raise ValueError(f"Unbalanced final dataset: {key}")
    for batch, counts in statistics["road_access_by_batch"].items():
        if counts.get("yes", 0) != counts.get("no", 0):
            raise ValueError(f"Unbalanced road access in map batch {batch}")
    scale = list(statistics["scale_letters"].values())
    if max(scale) - min(scale) > 1:
        raise ValueError("Scale choice positions are unbalanced")
    if statistics["direction_rotated_rate"] < config.min_rotated_direction:
        raise ValueError("Insufficient rotated direction questions")
    if statistics["direction_distinct_naive"] < config.north_probe_minimum:
        raise ValueError("Insufficient direction questions with visible page-up alternatives")
    if not all(count for family in statistics["family_by_knob"].values() for knob in family.values()
               for count in knob.values()):
        raise ValueError("A family-by-knob cell is empty")
