"""Compute prior, chance and question-only baselines."""
from collections import Counter, defaultdict
from pathlib import Path

from nakshabench.config import Config
from nakshabench.evaluate.adapters import valid_answers
from nakshabench.evaluate.runner import configured_blind, run_evaluation, Model
from nakshabench.io import read_jsonl, write_json, write_jsonl
from nakshabench.schemas import Task


def run_baselines(tasks_path: Path, results_dir: Path, config: Config, *, blind: bool = True) -> dict:
    tasks = [Task.model_validate(row) for row in read_jsonl(tasks_path)]
    blind_model = configured_blind(config) if blind else None
    models = [Model("offline", "random")]
    if blind_model is not None:
        models.append(blind_model)
    index = run_evaluation(tasks_path, results_dir, config, models)
    majority_rows = []
    families: dict[str, list[Task]] = defaultdict(list)
    for task in tasks:
        families[task.family].append(task)
    analytical = {}
    for family, members in families.items():
        support = Counter(task.answer for task in members)
        common = min(support, key=lambda answer: (-support[answer], str(answer)))
        analytical[family] = sum(1 / len(valid_answers(task, config)) for task in members) / len(members)
        majority_rows.extend({"task_id": task.task_id, "prediction": common, "correct": task.answer == common}
                             for task in members)
    random_rows = {row["task_id"]: row for row in read_jsonl(results_dir / index["models"]["random"]["file"])}
    expected = sum(1 / len(valid_answers(task, config)) for task in tasks)
    variance = sum((1 - 1 / len(valid_answers(task, config))) / len(valid_answers(task, config)) for task in tasks)
    actual = sum(row["correct"] for row in random_rows.values())
    blind_status = {"status": "pending", "reason": "No blind model with a configured provider key was selected."}
    if blind_model is not None:
        blind_entry = index["models"][blind_model.display_name]
        errors = blind_entry["call_errors"]
        state = "complete" if not errors else ("unavailable" if errors == len(tasks) else "partial")
        blind_status = {"status": state, "model": blind_model.display_name}
    baseline = {
        "tasks_sha256": index["tasks_sha256"],
        "majority": {"correct": sum(row["correct"] for row in majority_rows), "total": len(tasks),
                     "detail": "In-sample majority answer within each family."},
        "chance": {"expected_correct": expected, "total": len(tasks), "rate": expected / len(tasks),
                   "per_family": analytical, "random_observed": actual,
                   "observed_z_score": (actual - expected) / variance ** .5 if variance else 0.,
                   "random_support_valid": all(random_rows[task.task_id]["parsed_answer"] in valid_answers(task, config)
                                               for task in tasks)},
        "blind": blind_status,
    }
    if not baseline["chance"]["random_support_valid"]:
        raise RuntimeError("Random adapter predicted outside its analytical support")
    write_jsonl(results_dir / "majority.jsonl", majority_rows)
    write_json(results_dir / "baselines.json", baseline)
    return baseline
