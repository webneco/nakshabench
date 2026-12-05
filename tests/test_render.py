from hashlib import sha256
from pathlib import Path

import pytest
from PIL import Image
from shapely.geometry import Polygon, box

from nakshabench.config import load_config
from nakshabench.generate.geometry import generate_scene
from nakshabench.render.map_image import render_scene
from nakshabench.schemas import Knobs


@pytest.mark.parametrize("script,level", [("latin", 0), ("devanagari", 3)])
def test_render(tmp_path: Path, script: str, level: int) -> None:
    config = load_config()
    knobs = Knobs(plot_count_tier="medium", label_px_tier="medium", rotation="rotated",
                  degradation=level, script=script)
    scene = generate_scene("render", config.seed, knobs, config)
    first, second = tmp_path / "a.png", tmp_path / "b.png"
    meta = render_scene(scene, config, first)
    assert meta == render_scene(scene, config, second)
    assert sha256(first.read_bytes()).digest() == sha256(second.read_bytes()).digest()
    with Image.open(first) as image:
        assert image.size == (1024, 1024)
        assert not image.info
    assert len(meta.label_boxes) >= len(scene.plots) * .75
    for label, bounds in meta.label_boxes.items():
        rings = meta.polygons[label]
        assert Polygon(rings[0], rings[1:]).covers(box(*bounds).buffer(config.label_margin_px - .001))
        assert meta.dark_pixels[label] > 0
