"""Accuracy, diagnostic counts and matched comparisons from recorded responses."""
from math import sqrt
from typing import Iterable

from nakshabench.schemas import Result, Task


def wilson(success: int, total: int) -> tuple[float, float]:
    if total <= 0 or not 0 <= success <= total:
        raise ValueError("Wilson interval requires 0 <= successes <= total and total > 0")
    z = 1.959963984540054
    p = success / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * sqrt((p * (1 - p) + z * z / (4 * total)) / total) / denominator
    return max(0., center - margin), min(1., center + margin)


def tally(responses: Iterable[Result]) -> dict:
    usable = [result for result in responses if result.error is None]
    n = len(usable)
    correct = sum(result.correct for result in usable)
    parse_failures = sum(result.error_type == "parse_failure" for result in usable)
    return {"correct": correct, "scored": n, "accuracy": correct / n if n else None,
            "wilson_95": wilson(correct, n) if n else None, "parse_failures": parse_failures,
            "parse_failure_rate": parse_failures / n if n else None}


def measure_model(tasks: dict[str, Task], responses: dict[str, Result],
                  knob_levels: dict[str, list[str | int]]) -> dict:
    scored = [(tasks[key], result) for key, result in responses.items() if result.error is None]
    families = sorted({task.family for task in tasks.values()})
    by_family = {family: tally(result for task, result in scored if task.family == family)
                 for family in families}
    by_knob = {name: {str(level): tally(result for task, result in scored if getattr(task.knobs, name) == level)
                      for level in values} for name, values in knob_levels.items()}
    probes = [(task, result) for task, result in scored if task.is_north_probe]
    page_up = sum(result.parsed_answer == task.naive_answer for task, result in probes)
    scripts = by_knob["script"]
    devanagari = scripts.get("devanagari", {}).get("accuracy")
    latin = scripts.get("latin", {}).get("accuracy")
    gap = devanagari - latin if devanagari is not None and latin is not None else None
    return {
        "overall": tally(responses.values()),
        "dataset_tasks": len(tasks),
        "provider_errors": sum(result.error is not None for result in responses.values()),
        "by_family": by_family, "by_knob": by_knob,
        "ignored_north": {"count": page_up, "denominator": len(probes),
                          "eligible": sum(task.is_north_probe for task in tasks.values()),
                          "rate": page_up / len(probes) if probes else None},
        "devanagari_minus_latin": gap,
    }


def matched_gap(vision: dict[str, Result], comparison: dict[str, Result]) -> dict:
    shared = [key for key, result in vision.items() if result.error is None and key in comparison
              and comparison[key].error is None]
    difference = sum(int(vision[key].correct) - int(comparison[key].correct) for key in shared)
    return {"paired_tasks": len(shared), "accuracy_gap": difference / len(shared) if shared else None,
            "vision": tally(vision[key] for key in shared),
            "reference": tally(comparison[key] for key in shared)}
