import ast
from pathlib import Path
import sys

import pytest

from nakshabench.verifier.geometry import area_centroid, contains, length, overlaps, segments, straight_length


def rectangle(x1: float, y1: float, x2: float, y2: float) -> list:
    return [[[x1, y1], [x2, y1], [x2, y2], [x1, y2], [x1, y1]]]


def test_geometry_fixtures() -> None:
    square = rectangle(0, 0, 10, 10)
    split = [[[10, 0], [20, 0], [20, 10], [10, 10], [10, 4], [10, 0]]]
    edge = overlaps(segments(square), segments(split), .01)
    assert length(edge) == pytest.approx(10)
    assert straight_length(edge, .01) == pytest.approx(10)
    assert not overlaps(segments(square), segments(rectangle(10, 10, 20, 20)), .01)
    assert not overlaps(segments(square), segments(rectangle(16, 0, 26, 10)), .01)
    shifted = rectangle(10.007, 0, 20, 10)
    assert length(overlaps(segments(square), segments(shifted), .01)) == pytest.approx(10)

    with_hole = square + rectangle(2, 2, 4, 4)
    area, center = area_centroid(with_hole)
    assert area == 96
    assert center == pytest.approx((61 / 12, 61 / 12))
    assert contains(with_hole, (6, 7))
    assert not contains(with_hole, (3, 3))


def test_verifier_imports() -> None:
    root = Path(__file__).resolve().parents[1] / "nakshabench" / "verifier"
    for path in root.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                imported = {name.name.split(".")[0] for name in node.names}
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                imported = {node.module.split(".")[0]}
            elif isinstance(node, ast.ImportFrom):
                assert node.level == 1 and (root / f"{node.module}.py").is_file()
                continue
            else:
                continue
            assert imported <= sys.stdlib_module_names | {"numpy"}


def test_road_frontage_grid_offset() -> None:
    import numpy as np

    from nakshabench.verifier.geometry import length, overlaps

    plot = np.array([[[-47.86, 202.42], [-55.08, 166.82]]])
    road = np.array([[[-55.08, 166.83], [-47.86, 202.43]]])
    assert not overlaps(plot, road, 1e-8)
    assert length(overlaps(plot, road, 0.01)) == pytest.approx(36.3149624)
