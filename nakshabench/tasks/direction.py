"""Resolve a unique adjacent plot in a true compass direction."""
from math import atan2, degrees
from typing import Iterator

from nakshabench.schemas import Task
from nakshabench.tasks.common import Context, Rejection

FAMILY = "direction"
DIRECTIONS = {"north": 0, "east": 90, "south": 180, "west": 270}


def _unique(bearings: dict[int, float], angle: float, inner: float, outer: float) -> int | None:
    offsets = {key: abs((bearing - angle + 180) % 360 - 180) for key, bearing in bearings.items()}
    winners = [key for key, offset in offsets.items() if offset <= inner]
    if len(winners) == 1 and all(offset > outer for key, offset in offsets.items() if key != winners[0]):
        return winners[0]
    return None


def propose(context: Context) -> Iterator[Task | Rejection]:
    inner, outer = context.config.direction_inner_deg, context.config.direction_outer_deg
    coordinates = [(plot, direction) for plot in context.plots for direction in DIRECTIONS]
    for idx in context.rng.permutation(len(coordinates)):
        plot, direction = coordinates[idx]
        key = f"{plot}-{direction}"
        if context.edge_ambiguous(plot):
            yield context.reject(FAMILY, key, "direction_adjacency_ambiguous")
            continue
        origin = context.centroids[plot]
        bearings = {other: degrees(atan2(context.centroids[other].x - origin.x,
                                         context.centroids[other].y - origin.y)) % 360
                    for other in context.neighbours[plot]}
        target = DIRECTIONS[direction]
        winner = _unique(bearings, target, inner, outer)
        if winner is None:
            yield context.reject(FAMILY, key, "direction_no_unique_neighbour")
            continue
        naive = _unique(bearings, target + context.scene.rotation, inner, outer) if context.scene.rotation else None
        yield context.task(FAMILY, key,
                           f"Using the north arrow, which plot directly adjacent to plot {context.labels[plot]} "
                           f"lies to its {direction}?",
                           "plot_id", context.labels[winner], [plot, winner], target=direction,
                           naive_answer=context.labels[naive] if naive is not None else None)
