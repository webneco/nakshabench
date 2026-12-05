"""Recompute answers from plain JSON structures without GEOS or generator imports."""
from functools import lru_cache
from math import floor
from typing import Any

import numpy as np

from .geometry import area_centroid, bearing, contains, interior, length, overlaps, segments, straight_length


class Verifier:
    def __init__(self, scene: dict[str, Any], config: dict[str, Any]) -> None:
        self.scene = scene
        self.config = config
        self.tolerance = float(config["grid_m"])
        self.plots = {plot["id"]: plot for plot in scene["plots"]}
        self.segments = {key: segments(plot["polygon"]) for key, plot in self.plots.items()}
        self.bounds = {key: (edges.min(axis=(0, 1)), edges.max(axis=(0, 1)))
                       for key, edges in self.segments.items()}
        self.moments = {key: area_centroid(plot["polygon"]) for key, plot in self.plots.items()}
        self.road_segments = [segments(rings) for rings in scene["roads"]]

    @lru_cache(maxsize=4096)
    def _edges(self, a: int, b: int) -> list:
        a0, a1 = self.bounds[a]
        b0, b1 = self.bounds[b]
        if np.any(a1 + self.tolerance < b0) or np.any(b1 + self.tolerance < a0):
            return []
        return overlaps(self.segments[a], self.segments[b], self.tolerance)

    def neighbours(self, plot: int) -> dict[int, float]:
        return {other: length(self._edges(*sorted((plot, other)))) for other in self.plots if plot != other}

    def _direction(self, anchor: int, angles: dict[int, float], target: float) -> int | None:
        offsets = {other: min((angle - target) % 360, (target - angle) % 360)
                   for other, angle in angles.items()}
        inner = [other for other, angle in offsets.items() if angle <= self.config["direction_inner_deg"]]
        outer = [other for other, angle in offsets.items() if angle <= self.config["direction_outer_deg"]]
        if len(inner) == len(outer) == 1 and inner[0] != anchor:
            return self.plots[inner[0]]["label"]
        return None

    def recompute(self, task: dict[str, Any]) -> tuple[int | str | None, int | None]:
        family = task["family"]
        ids = task["plot_ids"]
        threshold = self.config["adjacent_m"]
        if family == "label_symbol":
            position = next(symbol["point"] for symbol in self.scene["symbols"] if symbol["kind"] == task["target"])
            matches = [plot["label"] for plot in self.plots.values() if contains(plot["polygon"], tuple(position))]
            return (matches[0] if len(matches) == 1 else None), None
        if family == "area_compare":
            a, b = ids
            if max(self.moments[a][0], self.moments[b][0]) / min(self.moments[a][0], self.moments[b][0]) < self.config["area_ratio"]:
                return None, None
            return max((self.moments[key][0], self.plots[key]["label"]) for key in ids)[1], None
        if family == "road_access":
            frontage = sum(length(overlaps(self.segments[ids[0]], road, self.tolerance))
                           for road in self.road_segments)
            lo, hi = self.config["ambiguous_road_m"]
            if lo <= frontage <= hi:
                return None, None
            return ("yes" if frontage >= threshold else "no"), None
        if family == "scale_length":
            metres = straight_length(self._edges(*sorted(ids)), self.tolerance)
            if metres is None or metres < self.config["scale_min_m"]:
                return None, None
            rounding = self.config["scale_round_m"]
            nearest = floor(metres / rounding + .5) * rounding
            matches = [key for key, value in task["choices"].items() if value == nearest]
            return (matches[0] if len(matches) == 1 else None), None
        if family == "block_count":
            block = next(block for block in self.scene["blocks"] if block["id"] == task["target"])
            members = {key for key, plot in self.plots.items()
                       if contains(block["polygon"], interior(plot["polygon"], self.moments[key][1]))}
            return (len(members) if members == set(ids) else None), None
        if family not in {"adjacency_count", "direction"}:
            raise ValueError(f"Unknown task family {family!r}")
        anchor = ids[0]
        shared = self.neighbours(anchor)
        lo, hi = self.config["ambiguous_edge_m"]
        if any(lo <= metres <= hi for metres in shared.values()):
            return None, None
        direct = [other for other, metres in shared.items() if metres >= threshold]
        if family == "adjacency_count":
            return (len(direct) if set(direct) == set(ids[1:]) else None), None
        angles = {other: bearing(self.moments[anchor][1], self.moments[other][1]) for other in direct}
        compass = ("north", "east", "south", "west").index(task["target"]) * 90
        correct = self._direction(anchor, angles, compass)
        naive = self._direction(anchor, angles, compass + self.scene["rotation"]) if self.scene["rotation"] else None
        return correct, naive
