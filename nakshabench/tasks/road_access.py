"""Check for positive shared road frontage."""
from typing import Iterator

from nakshabench.schemas import Task
from nakshabench.tasks.common import Context, Rejection

FAMILY = "road_access"


def propose(context: Context) -> Iterator[Task | Rejection]:
    low, high = context.config.ambiguous_road_m
    for plot in context.rng.permutation(list(context.plots)).tolist():
        length = context.plots[plot].boundary.intersection(context.roads.boundary).length
        key = str(plot)
        if low <= length <= high:
            yield context.reject(FAMILY, key, "road_contact_ambiguous")
        else:
            yield context.task(FAMILY, key, f"Does plot {context.labels[plot]} touch a road?",
                               "yes_no", "yes" if length >= context.config.adjacent_m else "no", [plot])
