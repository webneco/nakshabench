"""Count neighbours across a shared edge."""
from typing import Iterator

from nakshabench.schemas import Task
from nakshabench.tasks.common import Context, Rejection

FAMILY = "adjacency_count"


def propose(context: Context) -> Iterator[Task | Rejection]:
    low, high = context.config.adjacency_bounds
    for plot in context.rng.permutation(list(context.plots)).tolist():
        key = str(plot)
        neighbours = context.neighbours[plot]
        if context.edge_ambiguous(plot):
            yield context.reject(FAMILY, key, "adjacency_ambiguous")
        elif not low <= len(neighbours) <= high:
            yield context.reject(FAMILY, key, "adjacency_out_of_range")
        else:
            yield context.task(FAMILY, key, f"How many other plots share a boundary with plot {context.labels[plot]}?",
                               "integer", len(neighbours), [plot, *sorted(neighbours)])
