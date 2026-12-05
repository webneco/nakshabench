"""Numerical polygon operations independent of the scene generator."""
from math import atan2, degrees, hypot
from typing import Iterable

import numpy as np

Point = tuple[float, float]


def moment(ring: list[list[float]]) -> tuple[float, float, float]:
    """Return positive area and area-weighted first moments for a ring."""
    x, y = np.asarray(ring, dtype=float).T
    cross = x[:-1] * y[1:] - x[1:] * y[:-1]
    signed_area = float(sum(cross)) / 2
    if signed_area == 0:
        return 0., 0., 0.
    sign = 1 if signed_area > 0 else -1
    return abs(signed_area), float(sum((x[:-1] + x[1:]) * cross)) * sign / 6, float(
        sum((y[:-1] + y[1:]) * cross)) * sign / 6


def area_centroid(rings: list[list[list[float]]]) -> tuple[float, Point]:
    outer, *holes = [moment(ring) for ring in rings]
    area, mx, my = [outer[i] - sum(hole[i] for hole in holes) for i in range(3)]
    return area, (mx / area, my / area)


def _ring_contains(ring: list[list[float]], point: Point) -> bool:
    x, y = point
    crossings = sum((a[1] > y) != (b[1] > y)
                    and x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                    for a, b in zip(ring, ring[1:]))
    return bool(crossings % 2)


def contains(rings: list[list[list[float]]], point: Point) -> bool:
    return _ring_contains(rings[0], point) and not any(_ring_contains(hole, point) for hole in rings[1:])


def interior(rings: list[list[list[float]]], centroid: Point) -> Point:
    if contains(rings, centroid):
        return centroid
    heights = sorted({point[1] for ring in rings for point in ring})
    best_width, best = 0., None
    for low, high in zip(heights, heights[1:]):
        y = (low + high) / 2
        intersections = sorted(a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
                               for ring in rings for a, b in zip(ring, ring[1:])
                               if (a[1] > y) != (b[1] > y))
        for left, right in zip(intersections[::2], intersections[1::2]):
            if right - left > best_width:
                best_width, best = right - left, ((left + right) / 2, y)
    if best is None:
        raise ValueError("Polygon has no interior")
    return best


def segments(rings: list[list[list[float]]]) -> np.ndarray:
    return np.asarray([(a, b) for ring in rings for a, b in zip(ring, ring[1:]) if a != b], dtype=float)


def overlaps(first: np.ndarray, second: np.ndarray, tolerance: float) -> list[tuple[Point, Point]]:
    """Project collinear segments onto the first edge and union their intervals."""
    if not first.size or not second.size:
        return []
    result = []
    directions = first[:, 1] - first[:, 0]
    lengths = np.linalg.norm(directions, axis=1)
    unit = directions / lengths[:, None]
    vectors = second[None, ...] - first[:, 0, :][:, None, None, :]
    perpendicular = np.abs(unit[:, None, None, 0] * vectors[..., 1] - unit[:, None, None, 1] * vectors[..., 0])
    projections = (vectors * unit[:, None, None, :]).sum(axis=3)
    minimum = np.maximum(0, projections.min(axis=2))
    maximum = np.minimum(lengths[:, None], projections.max(axis=2))
    valid = (perpendicular.max(axis=2) <= tolerance + 1e-8) & (maximum - minimum > tolerance)
    for index in np.flatnonzero(valid.any(axis=1)):
        cols = np.flatnonzero(valid[index])
        intervals = sorted(zip(minimum[index, cols], maximum[index, cols]))
        union = [intervals[0]]
        for low, high in intervals[1:]:
            start, stop = union[-1]
            if low <= stop + tolerance:
                union[-1] = (start, max(stop, high))
            else:
                union.append((low, high))
        origin = first[index, 0]
        direction = unit[index]
        result.extend((tuple(origin + start * direction), tuple(origin + stop * direction))
                      for start, stop in union)
    return result


def length(parts: Iterable[tuple[Point, Point]]) -> float:
    return sum(hypot(b[0] - a[0], b[1] - a[1]) for a, b in parts)


def straight_length(parts: list[tuple[Point, Point]], tolerance: float) -> float | None:
    if not parts:
        return None
    start, end = parts[0]
    delta = np.asarray(end) - start
    direction = delta / np.linalg.norm(delta)
    intervals = []
    for a, b in parts:
        offsets = np.asarray([a, b]) - start
        if max(abs(direction[0] * offsets[:, 1] - direction[1] * offsets[:, 0])) > tolerance + 1e-8:
            return None
        intervals.append(sorted(offsets @ direction))
    intervals.sort()
    previous = intervals[0][1]
    for low, high in intervals[1:]:
        if low > previous + tolerance:
            return None
        previous = max(previous, high)
    return float(previous - intervals[0][0])


def bearing(origin: Point, destination: Point) -> float:
    return degrees(atan2(destination[0] - origin[0], destination[1] - origin[1])) % 360
