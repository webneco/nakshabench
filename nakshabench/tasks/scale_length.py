"""Measure a single straight edge against the map scale bar."""
from itertools import combinations
from math import floor
from typing import Iterator

from shapely.geometry import LineString
from shapely.ops import linemerge

from nakshabench.schemas import Task
from nakshabench.tasks.common import Context, Rejection

FAMILY = "scale_length"


def propose(context: Context) -> Iterator[Task | Rejection]:
    config = context.config
    pairs = [(a, b) for a, edges in context.edges.items() for b in edges if a < b]
    for idx in context.rng.permutation(len(pairs)):
        a, b = pairs[idx]
        key = f"{a}-{b}"
        edge = context.edges[a][b]
        if edge.geom_type == "MultiLineString":
            edge = linemerge(edge)
        if not isinstance(edge, LineString) or len(edge.simplify(config.grid_m).coords) != 2:
            yield context.reject(FAMILY, key, "scale_edge_not_single_straight")
            continue
        if edge.length < config.scale_min_m:
            yield context.reject(FAMILY, key, "scale_edge_too_short")
            continue
        rounded = {factor: floor(edge.length * factor / config.scale_round_m + .5) * config.scale_round_m
                   for factor in config.scale_factors}
        sets = [factors for factors in combinations(config.scale_factors, 4) if 1.0 in factors
                and all(y - x >= config.scale_option_gap * x
                        for x, y in zip(sorted(rounded[factor] for factor in factors),
                                        sorted(rounded[factor] for factor in factors)[1:]))]
        if not sets:
            yield context.reject(FAMILY, key, "scale_options_too_close")
            continue
        factors = sets[int(context.rng.integers(len(sets)))]
        choices = dict(zip("ABCD", [rounded[factors[i]] for i in context.rng.permutation(4)]))
        correct = next(letter for letter, value in choices.items() if value == rounded[1.0])
        options = ", ".join(f"{letter}) {value} m" for letter, value in choices.items())
        yield context.task(FAMILY, key,
                           f"Using the scale bar, approximately how long is the straight boundary shared by plot "
                           f"{context.labels[a]} and plot {context.labels[b]}? {options}.",
                           "choice", correct, [a, b], choices=choices, tolerance=config.scale_round_m / 2)
