"""Accuracy, diagnostic counts and matched comparisons from recorded responses."""
from collections import Counter
from math import hypot, sqrt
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


def difference_interval(first: dict, second: dict) -> tuple[float, float] | None:
    """Newcombe's hybrid score interval for two independent proportions."""
    if not first["scored"] or not second["scored"]:
        return None
    a, b = first["accuracy"], second["accuracy"]
    low_a, high_a = first["wilson_95"]
    low_b, high_b = second["wilson_95"]
    return a - b - hypot(a - low_a, high_b - b), a - b + hypot(high_a - a, b - low_b)


def intervals_separate(first, second) -> bool | None:
    if first is None or second is None:
        return None
    return first[1] < second[0] or second[1] < first[0]


def shared_vision_failures(tasks: dict[str, Task], models: dict[str, dict[str, Result]]) -> list[dict]:
    cases = []
    for key, task in sorted(tasks.items()):
        responses = {name: results[key] for name, results in models.items() if key in results}
        failures = [name for name, result in responses.items() if result.error is None and not result.correct]
        if len(failures) < 2:
            continue
        cases.append({"task_id": key, "family": task.family, "image_path": task.image_path, "question": task.question,
                      "correct_answer": task.answer, "failed_models": failures,
                      "model_answers": {name: {"answer": result.parsed_answer, "correct": result.correct,
                                               "error": result.error, "raw_response": result.raw_response}
                                        for name, result in responses.items()}})
    return cases


def failure_breakdown(tasks: dict[str, Task], responses: dict[str, Result],
                      knob_levels: dict[str, list[str | int]]) -> dict:
    cases = []
    for key, result in sorted(responses.items()):
        if result.error is not None or result.correct:
            continue
        task = tasks[key]
        cases.append({"task_id": key, "family": task.family, "expected": task.answer,
                      "answer": result.parsed_answer, "category": result.error_type,
                      "knobs": {name: getattr(task.knobs, name) for name in knob_levels}})
    family_counts = Counter(case["family"] for case in cases)
    knob_counts = Counter((name, level) for case in cases for name, level in case["knobs"].items())
    task_counts = Counter((name, getattr(task.knobs, name)) for task in tasks.values() for name in knob_levels)
    by_knob = {}
    for name, values in knob_levels.items():
        by_knob[name] = {}
        for level in values:
            failures = knob_counts[name, level]
            total = task_counts[name, level]
            by_knob[name][str(level)] = {"failures": failures, "tasks": total,
                                        "rate": failures / total if total else None}
    return {"total": len(cases), "cases": cases,
            "by_family": {family: family_counts[family] for family in sorted({task.family for task in tasks.values()})},
            "by_knob": by_knob}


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
        "devanagari_minus_latin_ci_95": difference_interval(scripts["devanagari"], scripts["latin"])
        if gap is not None else None,
    }


def matched_gap(vision: dict[str, Result], comparison: dict[str, Result]) -> dict:
    shared = [key for key, result in vision.items() if result.error is None and key in comparison
              and comparison[key].error is None]
    difference = sum(int(vision[key].correct) - int(comparison[key].correct) for key in shared)
    return {"paired_tasks": len(shared), "accuracy_gap": difference / len(shared) if shared else None,
            "vision": tally(vision[key] for key in shared),
            "reference": tally(comparison[key] for key in shared)}
