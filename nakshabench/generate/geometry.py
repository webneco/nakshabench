"""Generate a village, its partition and its map furniture parameters."""
from itertools import count
from math import cos, pi, sin

import numpy as np
from numpy.random import Generator
from scipy.spatial import Voronoi
from shapely import set_precision, unary_union
from shapely.affinity import rotate
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polylabel

from nakshabench.config import Config
from nakshabench.schemas import Block, Knobs, Plot, Scene, Symbol

VILLAGES = (
    "Ambarvith", "Ankurvesh", "Badalvaas", "Chandravith", "Chitradhan", "Dharanvesh",
    "Dhupkesh", "Dinkarvesh", "Gaganvith", "Gulmvesh", "Haritvaas", "Indravesh",
    "Jalvith", "Kesarvesh", "Kiranvith", "Kusumvaas", "Laharvesh", "Madhurvith",
    "Meghkesh", "Mittiresh", "Neelvaas", "Oasvith", "Palashvesh", "Parnvaas",
    "Pavanvith", "Phoolvesh", "Piyushvaas", "Raagvith", "Rangvesh", "Rimjhimvaas",
    "Rituvith", "Saanjhvesh", "Salilvaas", "Taranvith", "Tejvesh", "Vihanvith",
)


def rings(polygon: Polygon) -> list[list[tuple[float, float]]]:
    return [[(round(x, 2), round(y, 2)) for x, y in ring.coords]
            for ring in (polygon.exterior, *polygon.interiors)]


def polygon_parts(geometry: object) -> list[Polygon]:
    if geometry.is_empty:
        return []
    if geometry.geom_type == "Polygon":
        return [geometry]
    return [part for child in getattr(geometry, "geoms", ()) for part in polygon_parts(child)]


def _boundary(rng: Generator, config: Config, tier: str) -> Polygon:
    low, high = config.width_m
    position = ("easy", "medium", "hard").index(tier) / 2
    diameter = rng.uniform(low + (high - low) * position * .78,
                           low + (high - low) * (.22 + position * .78))
    angles = np.linspace(0, 2 * pi, 14, endpoint=False) + rng.uniform(-.13, .13, 14)
    radii = rng.uniform(.83, 1.05, 14) * diameter / 2
    points = np.column_stack((np.cos(angles) * radii, np.sin(angles) * radii))
    hull = Polygon(points).convex_hull
    vertices = list(hull.exterior.coords)[:-1]
    edge = int(rng.integers(len(vertices)))
    a, b = np.array(vertices[edge]), np.array(vertices[(edge + 1) % len(vertices)])
    midpoint = (a + b) / 2
    vertices.insert(edge + 1, tuple(midpoint * .89))
    return set_precision(Polygon(vertices), config.grid_m)


def _poisson(boundary: Polygon, size: int, rng: Generator) -> np.ndarray:
    left, bottom, right, top = boundary.bounds
    minimum = (boundary.area / size) ** .5 * .52
    points: list[tuple[float, float]] = []
    for attempt in count():
        if attempt and attempt % (size * 150) == 0:
            minimum *= .9
        point = (float(rng.uniform(left, right)), float(rng.uniform(bottom, top)))
        if boundary.contains(Point(point)) and all(
            (point[0] - x) ** 2 + (point[1] - y) ** 2 >= minimum ** 2 for x, y in points
        ):
            points.append(point)
            if len(points) == size:
                return np.asarray(points)
    raise AssertionError("unreachable")


def _voronoi(boundary: Polygon, points: np.ndarray, config: Config) -> list[Polygon]:
    extent = max(abs(value) for value in boundary.bounds) * 10
    guards = np.array([[-extent, -extent], [-extent, extent], [extent, -extent], [extent, extent]])
    diagram = Voronoi(np.vstack((points, guards)))
    cells = []
    for region_id in diagram.point_region[:len(points)]:
        vertices = diagram.regions[region_id]
        cell = set_precision(Polygon(diagram.vertices[vertices]), config.grid_m)
        cells.append(boundary.intersection(cell))
    return cells


def _roads(boundary: Polygon, rng: Generator, n_roads: int, config: Config) -> object:
    extent = max(abs(value) for value in boundary.bounds) * 1.5
    base = float(rng.uniform(0, pi))
    roads = []
    for index in range(n_roads):
        angle = base + ([0, pi / 2, .12][index])
        offset = float(rng.uniform(-.25, .25) * extent)
        if index == 2:
            offset += extent * (.36 if offset > 0 else -.36)
        points = []
        for x in np.linspace(-extent, extent, 4):
            y = offset + float(rng.uniform(-.065, .065) * extent)
            points.append((x * cos(angle) - y * sin(angle), x * sin(angle) + y * cos(angle)))
        road = set_precision(LineString(points).buffer(rng.uniform(*config.road_width_m) / 2,
                                                       cap_style="flat", join_style="mitre"), config.grid_m)
        roads.append(boundary.intersection(road))
    return set_precision(unary_union(roads), config.grid_m)


def _wide_enough(polygon: Polygon, config: Config) -> bool:
    if polygon.area < config.minimum_area_m2:
        return False
    rectangle = polygon.minimum_rotated_rectangle.exterior.coords
    return min(Point(rectangle[i]).distance(Point(rectangle[i + 1]))
               for i in range(4)) >= config.minimum_width_m


def _symbols(polygons: list[Polygon], labels: list[int], rng: Generator) -> list[Symbol]:
    hosts = []
    for index in rng.permutation(len(polygons)):
        polygon = polygons[index]
        pole = polylabel(polygon, tolerance=.35)
        clearance = pole.distance(polygon.boundary)
        if clearance > 23:
            hosts.append((index, pole, clearance))
    if len(hosts) < 3:
        return []
    hosts.sort(key=lambda host: host[2], reverse=True)
    symbols = []
    for kind, host in zip(("well", "temple", "school"), rng.permutation(3)):
        index, pole, clearance = hosts[host]
        angle = float(rng.uniform(0, 2 * pi))
        offset = clearance * .54
        point = (round(pole.x + cos(angle) * offset, 2), round(pole.y + sin(angle) * offset, 2))
        symbols.append(Symbol(kind=kind, plot_id=labels[index], point=point))
    return symbols


def generate_scene(map_id: str, seed: int, knobs: Knobs, config: Config,
                   village: str | None = None) -> Scene:
    rng = np.random.default_rng(seed)
    minimum, maximum = config.plot_counts[knobs.plot_count_tier]
    for _attempt in range(60):
        boundary = _boundary(rng, config, knobs.plot_count_tier)
        road_count = int(rng.integers(config.roads[0], config.roads[1] + 1))
        size = int(rng.integers(minimum, maximum + 1))
        size = max(5, size - road_count * max(1, round(size ** .5) - 1))
        points = _poisson(boundary, size, rng)
        for _step in range(config.lloyd_steps):
            cells = _voronoi(boundary, points, config)
            points = np.array([(cell.centroid.x, cell.centroid.y) for cell in cells])
        cells = _voronoi(boundary, points, config)
        roads = _roads(boundary, rng, road_count, config)
        regions = polygon_parts(boundary.difference(roads))
        regions.sort(key=lambda region: (region.centroid.x - region.centroid.y,
                                         -region.centroid.y, region.centroid.x))
        land = set_precision(boundary.difference(roads), config.grid_m)
        land_pieces = [part for cell in cells for part in polygon_parts(cell.intersection(land))]
        road_pieces = [part for cell in cells for part in polygon_parts(cell.intersection(roads))]
        polygons = [part for part in land_pieces if _wide_enough(part, config)]
        # Dissolving the partition retains grid nodes introduced by the cell cuts.
        boundary = unary_union([*land_pieces, *road_pieces], grid_size=config.grid_m)
        if boundary.geom_type != "Polygon" or not boundary.is_valid:
            continue
        roads = unary_union(road_pieces, grid_size=config.grid_m)
        if not minimum <= len(polygons) <= maximum:
            continue
        labels = [int(label) for label in rng.choice(np.arange(1, 1000), len(polygons), replace=False)]
        symbols = _symbols(polygons, labels, rng)
        if len(symbols) != 3:
            continue
        break
    else:
        raise RuntimeError(f"Couldn't generate viable geometry for {map_id}")

    members: dict[str, list[int]] = {chr(65 + index): [] for index in range(len(regions))}
    plots = []
    for polygon, label in zip(polygons, labels):
        anchor = polygon.representative_point()
        index = next(index for index, region in enumerate(regions) if region.covers(anchor))
        block = chr(65 + index)
        members[block].append(label)
        plots.append(Plot(id=label, label=label, polygon=rings(polygon), block=block))
    blocks = [Block(id=block, polygon=rings(region), members=sorted(members[block]))
              for block, region in zip(members, regions)]
    rotation = round(float(rng.uniform(*config.rotation_deg)), 6) if knobs.rotation == "rotated" else 0.0
    left, bottom, right, top = rotate(boundary, rotation, origin=(0, 0)).bounds
    metres_per_pixel = round(max((right - left) / (.84 * config.image_px),
                                 (top - bottom) / (.70 * config.image_px)), 10)
    return Scene(map_id=map_id, name=village or str(rng.choice(VILLAGES)), seed=seed,
                 boundary=rings(boundary), plots=plots, roads=[rings(road) for road in polygon_parts(roads)],
                 blocks=blocks, symbols=symbols, rotation=rotation, scale_m=int(rng.choice(config.scale_m)),
                 metres_per_pixel=metres_per_pixel, knobs=knobs)
