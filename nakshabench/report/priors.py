"""Audit answer frequencies and numerical option ranks in the accepted set."""
from collections import Counter, defaultdict

from nakshabench.config import Config
from nakshabench.evaluate.adapters import valid_answers
from nakshabench.evaluate.baselines import majority_answer
from nakshabench.report.metrics import tally, wilson
from nakshabench.schemas import Result, Task


def answer_prior_audit(tasks: list[Task], config: Config, blind: dict[str, Result]) -> dict:
    families = defaultdict(list)
    for task in tasks:
        families[task.family].append(task)

    by_family = {}
    for family, members in families.items():
        counts = Counter(task.answer for task in members)
        responses = [blind[task.task_id] for task in members if task.task_id in blind]
        common = majority_answer(counts)
        correct, total = counts[common], len(members)
        if family == "adjacency_count":
            low, high = config.adjacency_bounds
            for count in range(low, high + 1):
                counts.setdefault(count, 0)
        by_family[family] = {
            "total": total,
            "distribution": [{"answer": answer, "count": count} for answer, count in sorted(counts.items())],
            "majority": {"answer": common, "correct": correct, "scored": total, "accuracy": correct / total,
                         "wilson_95": wilson(correct, total)},
            "analytical_chance": sum(1 / len(valid_answers(task, config)) for task in members) / total,
            "blind": tally(responses),
        }
        if family == "adjacency_count":
            predictions = Counter(result.parsed_answer for result in responses
                                  if result.error is None and result.parsed_answer is not None)
            by_family[family]["blind_predictions"] = [
                {"answer": answer, "count": count} for answer, count in sorted(predictions.items())]

    rank_counts = dict.fromkeys(range(1, 5), 0)
    for task in families.get("scale_length", []):
        choices = task.choices or {}
        if len(set(choices.values())) != 4 or len(choices) != 4 or task.answer not in choices:
            raise ValueError(f"Scale task {task.task_id} must have four distinct choices and a valid answer")
        rank = sorted(choices.values()).index(choices[task.answer]) + 1
        rank_counts[rank] += 1
    total = sum(rank_counts.values())
    middle = rank_counts[2] + rank_counts[3]
    scale = {"total": total, "counts_by_rank": rank_counts, "middle_count": middle,
             "middle_rate": middle / total if total else None,
             "middle_bias": total > 0 and wilson(middle, total)[0] > .5,
             "factor_pool_forces_middle": (sum(factor < 1 for factor in config.scale_factors) < 3
                                           and sum(factor > 1 for factor in config.scale_factors) < 3)}

    adjacency = by_family.get("adjacency_count", {})
    adjacency_within_ci = None
    if adjacency and adjacency["blind"]["scored"] == adjacency["total"]:
        low, high = adjacency["majority"]["wilson_95"]
        adjacency_within_ci = low <= adjacency["blind"]["accuracy"] <= high
    return {"by_family": by_family, "scale_length": scale, "adjacency_blind_within_majority_ci": adjacency_within_ci}


def prior_findings(audit: dict) -> dict[str, str]:
    findings = {}
    adjacency = audit["by_family"].get("adjacency_count")
    within = audit["adjacency_blind_within_majority_ci"]
    if adjacency and within is not None:
        blind = adjacency["blind"]["accuracy"]
        chance = adjacency["analytical_chance"]
        majority = adjacency["majority"]
        low, high = majority["wilson_95"]
        if blind > chance:
            intro = (f"Blind adjacency accuracy ({blind:.1%}) exceeds uniform chance ({chance:.1%}). "
                     "The accepted Voronoi adjacency questions concentrate neighbour counts around a few values, "
                     "so the in-sample majority gives a better comparison for an answer prior. ")
        else:
            intro = f"Blind adjacency accuracy was {blind:.1%} against {chance:.1%} uniform chance. "
        position = "within" if within else "outside"
        guesses = adjacency["blind_predictions"]
        if guesses and len(guesses) <= 3:
            counts = ", ".join(f'{entry["answer"]} on {entry["count"]} tasks' for entry in guesses)
            intro += f"The blind model guessed {counts}. "
        findings["adjacency_count"] = (intro + f'The majority always answers {majority["answer"]} and achieves '
                                       f'{majority["correct"]}/{majority["scored"]} ({majority["accuracy"]:.1%}). '
                                       f'The blind accuracy falls {position} its 95% Wilson CI ({low:.1%} to {high:.1%}).')
    scale = audit["scale_length"]
    if scale["middle_bias"]:
        findings["scale_length"] = (f'The correct scale length has a middle numerical rank in '
                                    f'{scale["middle_count"]}/{scale["total"]} tasks ({scale["middle_rate"]:.1%}), '
                                    'versus 50% under uniform ranks. This is a known answer-prior bias.')
        if scale["factor_pool_forces_middle"]:
            findings["scale_length"] += (" The configured factor pool has fewer than three factors on each side of the "
                                         "correct factor, so a four-choice question forces a middle rank.")
    return findings
