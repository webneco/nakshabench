"""Compare areas using a minimum ratio and seeded presentation order."""
from itertools import combinations
from typing import Iterator

from nakshabench.schemas import Task
from nakshabench.tasks.common import Context, Rejection

FAMILY = "area_compare"


def propose(context: Context) -> Iterator[Task | Rejection]:
    pairs = list(combinations(sorted(context.plots), 2))
    for index in context.rng.permutation(len(pairs)):
        a, b = pairs[index]
        key = f"{a}-{b}"
        first_area, second_area = context.areas[a], context.areas[b]
        if max(first_area, second_area) / min(first_area, second_area) < context.config.area_ratio:
            yield context.reject(FAMILY, key, "area_ratio_below_minimum")
            continue
        larger = a if first_area > second_area else b
        if context.rng.integers(2):
            a, b = b, a
        yield context.task(FAMILY, key,
                           f"Which plot has the larger area, plot {context.labels[a]} or plot {context.labels[b]}?",
                           "plot_id", context.labels[larger], [a, b])
