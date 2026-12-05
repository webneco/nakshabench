"""Balanced map design and constrained task sampling."""
from collections import Counter, defaultdict
from itertools import combinations
from math import ceil, floor
from typing import Callable

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_array

from nakshabench.config import Config
from nakshabench.schemas import Knobs, Task
from nakshabench.tasks import FAMILIES


def levels(config: Config) -> dict[str, list[str | int]]:
    return {"plot_count_tier": list(config.plot_counts), "label_px_tier": list(config.font_sizes),
            "rotation": ["none", "rotated"], "degradation": config.degradation_levels,
            "script": config.script_levels}


def map_plan(config: Config) -> list[Knobs]:
    rng = np.random.default_rng(config.seed ^ 0xD3516)
    knob_levels = levels(config)
    best_score = float("inf")
    best = []
    for _attempt in range(192):
        columns = [rng.permutation(np.resize(np.asarray(values), config.n_maps)).tolist()
                   for values in knob_levels.values()]
        score = 0.
        for first, second in combinations(range(len(columns)), 2):
            counts = Counter(zip(columns[first], columns[second]))
            a, b = list(knob_levels.values())[first], list(knob_levels.values())[second]
            expected = config.n_maps / (len(a) * len(b))
            score += sum((counts[x, y] - expected) ** 2 / expected for x in a for y in b)
        rows = list(zip(*columns))
        score += (len(rows) - len(set(rows))) * 3
        if score < best_score:
            best_score, best = score, rows
    return [Knobs.model_validate(dict(zip(knob_levels, row))) for row in best]


def coverage(tasks: list[Task], config: Config) -> dict[str, dict[str, dict[str, int]]]:
    result = {}
    for family in FAMILIES:
        subset = [task for task in tasks if task.family == family]
        result[family] = {field: {str(level): sum(getattr(task.knobs, field) == level for task in subset)
                                  for level in values}
                          for field, values in levels(config).items()}
    return result


def _family_totals(config: Config) -> dict[str, int]:
    families = list(FAMILIES)
    direction_slots = 0
    if config.north_probe_minimum:
        direction_slots = max(ceil(config.n_tasks / len(families)), ceil(config.north_probe_minimum * 4 / 3))
        families.remove("direction")
        if config.n_tasks - direction_slots < len(families):
            raise ValueError("Task budget cannot fit the north-probe minimum and every family")
    quotient, remainder = divmod(config.n_tasks - direction_slots, len(families))
    totals = {family: quotient + int(index < remainder) for index, family in enumerate(families)}
    if direction_slots:
        totals["direction"] = direction_slots
    if totals["road_access"] % 2 and config.n_tasks >= 14:
        donors = [family for family in families if totals[family] > totals["road_access"]]
        if donors:
            totals[donors[-1]] -= 1
            totals["road_access"] += 1
        else:
            recipient = min((family for family in families if family != "road_access"), key=totals.__getitem__)
            totals[recipient] += 1
            totals["road_access"] -= 1
    return {family: totals[family] for family in FAMILIES}


def select_tasks(pool: list[Task], config: Config) -> list[Task]:
    """Select exact family totals and minimize deviations from knob targets."""
    n = len(pool)
    rng = np.random.default_rng(config.seed ^ 0x57A7)
    costs = [cost - config.naive_probe_weight if task.is_north_probe else cost
             for cost, task in zip(rng.uniform(0, .025, n), pool)]
    lo = [0.] * n
    hi = [1.] * n
    integrality = [1] * n
    lower: list[float] = []
    upper: list[float] = []
    row_ids: list[int] = []
    col_ids: list[int] = []
    data: list[float] = []

    def add(indices: list[int], minimum: float, maximum: float,
            coefficients: list[float] | None = None) -> None:
        row_ids.extend([len(lower)] * len(indices))
        col_ids.extend(indices)
        data.extend(coefficients if coefficients is not None else [1.] * len(indices))
        lower.append(minimum)
        upper.append(maximum)

    by_family: dict[str, list[int]] = defaultdict(list)
    by_map: dict[str, list[int]] = defaultdict(list)
    for index, task in enumerate(pool):
        by_family[task.family].append(index)
        by_map[task.map_id].append(index)
    full_design = config.full_design
    totals = _family_totals(config)
    for family, count in totals.items():
        indices = by_family[family]
        add(indices, count, count)
        if not count:
            continue
        if len(indices) < count:
            raise ValueError(f"{family} has {len(indices)} eligible candidates for {count} slots")
        for field, values in levels(config).items():
            ideal = count / len(values)
            for value in values:
                matching = [index for index in indices if getattr(pool[index].knobs, field) == value]
                if full_design:
                    if not matching:
                        raise ValueError(f"No eligible {family} candidate for {field}={value}")
                    add(matching, 1, np.inf)
                if not matching:
                    continue
                deviation = len(costs)
                costs.append(1.)
                lo.append(0.)
                hi.append(np.inf)
                integrality.append(0)
                add([*matching, deviation], -np.inf, ideal,
                    [1.] * len(matching) + [-1.])
                add([*matching, deviation], ideal, np.inf,
                    [1.] * len(matching) + [1.])

    for indices in by_map.values():
        if full_design:
            add(indices, 1, max(8, ceil(config.n_tasks / config.n_maps) * 2))

    def split(family: str, predicate: Callable[[Task], bool]) -> None:
        indices = [i for i in by_family[family] if predicate(pool[i])]
        count = totals[family]
        add(indices, floor(count / 2), ceil(count / 2))

    split("area_compare", lambda task: task.plot_ids[0] == task.answer)
    split("road_access", lambda task: task.answer == "yes")
    if full_design:
        batches: dict[int, list[int]] = defaultdict(list)
        for index in by_family["road_access"]:
            batch = (int(pool[index].map_id.rsplit("-", 1)[1]) - 1) // 6
            batches[batch].append(index)
        for indices in batches.values():
            add(indices, 0, 0, [1. if pool[i].answer == "yes" else -1. for i in indices])
    for letter in "ABCD":
        indices = [i for i in by_family["scale_length"] if pool[i].answer == letter]
        total = totals["scale_length"]
        add(indices, floor(total / 4), ceil(total / 4))
    if full_design:
        add([i for i in by_family["direction"] if pool[i].knobs.rotation == "rotated"],
            ceil(totals["direction"] * config.min_rotated_direction), np.inf)
    if config.north_probe_minimum:
        probes = [i for i in by_family["direction"] if pool[i].is_north_probe]
        if len(probes) < config.north_probe_minimum:
            raise ValueError(f"Only {len(probes)} verified north probes for {config.north_probe_minimum} required")
        add(probes, config.north_probe_minimum, np.inf)
        by_anchor = defaultdict(list)
        probes_by_map = defaultdict(list)
        for index in probes:
            task = pool[index]
            by_anchor[task.map_id, task.plot_ids[0]].append(index)
            probes_by_map[task.map_id].append(index)
        for indices in by_anchor.values():
            add(indices, 0, 1)
        for indices in probes_by_map.values():
            add(indices, 0, 4)

    matrix = coo_array((data, (row_ids, col_ids)), shape=(len(lower), len(costs))).tocsc()
    result = milp(costs, integrality=integrality, bounds=Bounds(lo, hi),
                  constraints=LinearConstraint(matrix, lower, upper),
                  options={"node_limit": 3000, "mip_rel_gap": .005})
    if result.x is None:
        raise ValueError(f"Could not select a balanced dataset: {result.message}")
    selected = [task for task, choice in zip(pool, result.x[:n]) if choice > .5]
    if len(selected) != config.n_tasks:
        raise RuntimeError("Sampling returned the wrong number of tasks")
    return sorted(selected, key=lambda task: (task.map_id, task.family, task.task_id))


def oversample(groups: dict[str, dict[str, list[Task]]], config: Config) -> list[Task]:
    """Round-robin families across shuffled maps for broad candidate coverage."""
    rng = np.random.default_rng(config.seed ^ 0xC411D)
    candidates = []
    for family, total in _family_totals(config).items():
        maps = list(groups[family])
        ordered = [groups[family][maps[index]] for index in rng.permutation(len(maps))]
        requested = total * config.candidate_multiplier
        added = 0
        for depth in range(max(map(len, ordered), default=0)):
            for tasks in ordered:
                if depth < len(tasks) and added < requested:
                    candidates.append(tasks[depth])
                    added += 1
    return candidates
