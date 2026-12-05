from itertools import combinations

import pytest
from shapely.geometry import Point, Polygon

from nakshabench.config import load_config
from nakshabench.generate.geometry import generate_scene
from nakshabench.schemas import Knobs


@pytest.mark.parametrize("tier", ["easy", "medium", "hard"])
def test_geometry(tier: str) -> None:
    config = load_config()
    knobs = Knobs(plot_count_tier=tier, label_px_tier="medium", rotation="rotated",
                  degradation=0, script="latin")
    scene = generate_scene(tier, config.seed, knobs, config)
    boundary = Polygon(scene.boundary[0], scene.boundary[1:])
    plots = {plot.id: Polygon(plot.polygon[0], plot.polygon[1:]) for plot in scene.plots}
    assert len(plots) == len({plot.label for plot in scene.plots}) == len(scene.plots)
    assert config.plot_counts[tier][0] <= len(plots) <= config.plot_counts[tier][1]
    for polygon in plots.values():
        assert polygon.is_valid
        assert polygon.difference(boundary).area < 0.1
    for first, second in combinations(plots.values(), 2):
        assert first.intersection(second).area < 1e-7
    for rings in [scene.boundary, *scene.roads, *(plot.polygon for plot in scene.plots),
                  *(block.polygon for block in scene.blocks)]:
        for ring in rings:
            for x, y in ring:
                assert x / config.grid_m == pytest.approx(round(x / config.grid_m), abs=1e-8)
                assert y / config.grid_m == pytest.approx(round(y / config.grid_m), abs=1e-8)
    assert len({symbol.plot_id for symbol in scene.symbols}) == 3
    assert all(plots[symbol.plot_id].contains(Point(symbol.point)) for symbol in scene.symbols)
    assert generate_scene(tier, config.seed, knobs, config) == scene
