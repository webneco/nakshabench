"""Compute prior, chance and question-only baselines."""
import math
from collections import Counter, defaultdict
from dataclasses import replace
from hashlib import sha256
from pathlib import Path

from nakshabench.config import Config
from nakshabench.evaluate.adapters import valid_answers
from nakshabench.evaluate.runner import configured_blind, run_evaluation, Model
from nakshabench.io import read_jsonl, write_json, write_jsonl
from nakshabench.schemas import Answer, Task


def majority_answer(distribution: Counter[Answer]) -> Answer:
    return min(distribution, key=lambda answer: (-distribution[answer], str(answer)))


def majority_predictions(tasks: list[Task]) -> dict[str, Answer]:
    distributions: dict[str, Counter[Answer]] = defaultdict(Counter)
    for task in tasks:
        if task.answer_type != "plot_id":
            distributions[task.family][task.answer] += 1
    modes = {family: majority_answer(counts) for family, counts in distributions.items()}
    return {task.task_id: task.plot_ids[0] if task.family == "area_compare" else modes[task.family]
            for task in tasks if task.family == "area_compare" or task.family in modes}


def scale_answer_rank(task: Task) -> int:
    choices = task.choices or {}
    if len(choices) != 4 or len(set(choices.values())) != 4 or task.answer not in choices:
        raise ValueError(f"Scale task {task.task_id} must have four distinct choices and a valid answer")
    return sorted(choices.values()).index(choices[task.answer]) + 1


def guessing_chance(task: Task, config: Config) -> float:
    if task.family == "scale_length":
        return .5 if scale_answer_rank(task) in {2, 3} else 0.
    return 1 / len(valid_answers(task, config))


def run_baselines(tasks_path: Path, results_dir: Path, config: Config, *, blind: bool = True,
                  best_guess: bool = False) -> dict:
    blind_model = configured_blind(config) if blind else None
    if best_guess and blind_model is None:
        raise ValueError("Best-guess evaluation requires a configured blind model and its provider key")
    models = [Model("offline", "random")]
    if blind_model is not None:
        models.append(replace(blind_model, mode="blind_guess") if best_guess else blind_model)
    index = run_evaluation(tasks_path, results_dir, config, models)
    return write_reference_baselines(tasks_path, results_dir, config, index)


def write_reference_baselines(tasks_path: Path, results_dir: Path, config: Config, index: dict) -> dict:
    """Refresh derived predictions and chance from saved runs without invoking an adapter."""
    if index["tasks_sha256"] != sha256(tasks_path.read_bytes()).hexdigest():
        raise ValueError("Recorded responses belong to a different task set")
    tasks = [Task.model_validate(row) for row in read_jsonl(tasks_path)]
    predictions = majority_predictions(tasks)
    majority_rows = [{"task_id": task.task_id, "prediction": predictions[task.task_id],
                      "correct": task.answer == predictions[task.task_id]}
                     for task in tasks if task.task_id in predictions]
    families: dict[str, list[float]] = defaultdict(list)
    for task in tasks:
        families[task.family].append(guessing_chance(task, config))
    analytical = {family: math.fsum(rates) / len(rates) for family, rates in families.items()}
    random_rows = {row["task_id"]: row for row in read_jsonl(results_dir / index["models"]["random"]["file"])}
    expected = sum(sum(rates) for rates in families.values())
    uniform = [1 / len(valid_answers(task, config)) for task in tasks]
    uniform_expected = sum(uniform)
    variance = sum(rate * (1 - rate) for rate in uniform)
    actual = sum(row["correct"] for row in random_rows.values())
    blind_status = {"status": "pending", "reason": "No blind model with a configured provider key was selected."}
    baseline = {
        "tasks_sha256": index["tasks_sha256"],
        "majority": {"correct": sum(row["correct"] for row in majority_rows), "total": len(majority_rows),
                     "detail": "First-listed plot for area comparison, in-sample mode for non-plot-ID families."},
        "chance": {"expected_correct": expected, "total": len(tasks), "rate": expected / len(tasks),
                   "per_family": analytical, "random_observed": actual,
                   "uniform_expected_correct": uniform_expected,
                   "uniform_observed_z_score": (actual - uniform_expected) / variance ** .5 if variance else 0.,
                   "random_support_valid": all(random_rows[task.task_id]["parsed_answer"] in valid_answers(task, config)
                                               for task in tasks)},
        "blind": blind_status,
    }
    for name, entry in index["models"].items():
        mode = entry["mode"]
        if mode in {"blind", "blind_guess"}:
            scored = entry["total"] - entry["call_errors"]
            state = "complete" if scored == len(tasks) else "partial" if scored else "unavailable"
            baseline[mode] = {"status": state, "model": name, "scored": scored, "dataset_tasks": len(tasks)}
    if not baseline["chance"]["random_support_valid"]:
        raise RuntimeError("Random adapter predicted outside its analytical support")
    write_jsonl(results_dir / "majority.jsonl", majority_rows)
    write_json(results_dir / "baselines.json", baseline)
    return baseline
