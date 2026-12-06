"""Render guarantees that the geometry verifier does not recompute."""
from pathlib import Path

import numpy as np
from PIL import Image

from nakshabench.schemas import RenderMetadata, Scene

# The frozen maps draw the scale bar at this row. Measured runs sit within 1.7 px
# of scale_m / metres_per_pixel, so 4 px still catches a 25 percent length change.
SCALE_BAR_TOLERANCE_PX = 4.0
_SCALE_ROW = (910, 924)
_SCALE_COLUMNS = (50, 700)
_DARK_LEVEL = 80


def measure_scale_bar_px(path: Path) -> float | None:
    """Return the longest dark horizontal run on the scale-bar row, in pixels."""
    with Image.open(path) as image:
        grey = np.asarray(image.convert("L"))
    top, bottom = _SCALE_ROW
    left, right = _SCALE_COLUMNS
    if grey.shape[0] < bottom or grey.shape[1] < right:
        return None
    columns = (grey[top:bottom, left:right] < _DARK_LEVEL).any(axis=0)
    best = 0
    start = None
    for index, flag in enumerate(columns.tolist()):
        if flag and start is None:
            start = index
        elif not flag and start is not None:
            best = max(best, index - start)
            start = None
    if start is not None:
        best = max(best, len(columns) - start)
    return float(best) if best else None


def map_guarantee_issues(scene: Scene, metadata: RenderMetadata, image: Path) -> list[str]:
    """Return broken scale-bar and north-arrow guarantees for one rendered map."""
    issues = []
    expected_angle = (-scene.rotation) % 360
    delta = abs((metadata.north_arrow_angle - expected_angle + 180) % 360 - 180)
    if delta > 1e-4:
        issues.append("qa_north_arrow")
    expected_px = scene.scale_m / scene.metres_per_pixel
    measured = measure_scale_bar_px(image)
    if measured is None or abs(measured - expected_px) > SCALE_BAR_TOLERANCE_PX:
        issues.append("qa_scale_bar_length")
    return issues
