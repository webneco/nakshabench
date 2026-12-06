"""Fast checks that fail when a deliberate verifier or QA fault is introduced."""
from nakshabench.config import load_config
from nakshabench.qa.checks import label_checks
from nakshabench.schemas import Knobs, Plot, RenderMetadata, Scene
from nakshabench.verifier import Verifier
from nakshabench.verifier.geometry import overlaps, segments


def _ring(x1: float, y1: float, x2: float, y2: float) -> list:
    return [[x1, y1], [x2, y1], [x2, y2], [x1, y2], [x1, y1]]


def _polygon(x1: float, y1: float, x2: float, y2: float) -> list:
    return [_ring(x1, y1, x2, y2)]


def _plot(plot_id: int, label: int, polygon: list) -> dict:
    return {"id": plot_id, "label": label, "block": "A", "polygon": polygon}


def _scene(plots: list[dict], **fields: object) -> dict:
    scene = {"plots": plots, "roads": [], "blocks": [], "symbols": [], "rotation": 0.0}
    scene.update(fields)
    return scene


def test_area_comparison_returns_larger_plot() -> None:
    scene = _scene([
        _plot(1, 11, _polygon(0, 0, 10, 10)),
        _plot(2, 22, _polygon(30, 0, 50, 20)),
    ])
    answer, _naive = Verifier(scene, load_config().model_dump()).recompute(
        {"family": "area_compare", "plot_ids": [1, 2]})
    assert answer == 22


def test_corner_touch_is_not_shared_edge() -> None:
    square = _polygon(0, 0, 10, 10)
    corner = _polygon(10, 10, 20, 20)
    assert overlaps(segments(square), segments(corner), 0.01) == []


def test_direction_naive_uses_rotation() -> None:
    scene = _scene([
        _plot(1, 11, _polygon(0, 0, 10, 10)),
        _plot(2, 22, _polygon(0, 10, 10, 20)),
        _plot(3, 33, _polygon(10, 0, 20, 10)),
    ], rotation=90.0)
    answer, naive = Verifier(scene, load_config().model_dump()).recompute(
        {"family": "direction", "plot_ids": [1, 2], "target": "north"})
    assert answer == 22
    assert naive == 33


def test_block_count_matches_members() -> None:
    scene = _scene([
        _plot(1, 11, _polygon(0, 0, 10, 10)),
        _plot(2, 22, _polygon(15, 0, 25, 10)),
    ], blocks=[{"id": "A", "members": [1, 2], "polygon": _polygon(0, 0, 40, 20)}])
    answer, _naive = Verifier(scene, load_config().model_dump()).recompute(
        {"family": "block_count", "plot_ids": [1, 2], "target": "A"})
    assert answer == 2


def test_label_box_must_lie_inside_plot() -> None:
    config = load_config()
    scene = Scene(map_id="map-guard", name="Guard", seed=1, boundary=_polygon(0, 0, 80, 80),
                  plots=[Plot(id=1, label=11, block="A", polygon=_polygon(0, 0, 40, 40))],
                  roads=[], blocks=[], symbols=[], rotation=0, scale_m=50, metres_per_pixel=1,
                  knobs=Knobs(plot_count_tier="easy", label_px_tier="large", rotation="none",
                              degradation=0, script="latin"))
    metadata = RenderMetadata(polygons={1: _polygon(0, 0, 40, 40)}, label_boxes={1: (200, 200, 220, 220)},
                              label_sizes={1: 16}, symbol_boxes={}, block_boxes={}, legend_box=(900, 900, 910, 920),
                              transform=(1, 0, 0, 1, 0, 0), north_arrow_angle=0, dark_pixels={1: 8})
    assert label_checks(scene, metadata, config)[1] == "qa_label_outside_plot"


def test_shared_edge_uses_grid_tolerance() -> None:
    start, end = [-47.86, 202.42], [-55.08, 166.82]
    shifted_start, shifted_end = [-47.86, 202.43], [-55.08, 166.83]
    scene = _scene([_plot(1, 11, _offset_polygon(start, end))], roads=[_offset_polygon(shifted_start, shifted_end)])
    answer, _naive = Verifier(scene, load_config().model_dump()).recompute(
        {"family": "road_access", "plot_ids": [1]})
    assert answer == "yes"


def _offset_polygon(start: list[float], end: list[float], width: float = 8.0) -> list:
    delta_x, delta_y = end[0] - start[0], end[1] - start[1]
    length = (delta_x ** 2 + delta_y ** 2) ** 0.5
    offset_x, offset_y = -delta_y / length * width, delta_x / length * width
    return [[start, end, [end[0] + offset_x, end[1] + offset_y],
             [start[0] + offset_x, start[1] + offset_y], start]]
