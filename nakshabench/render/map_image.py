"""Deterministic survey-style map artwork and render evidence."""
from functools import lru_cache
from io import BytesIO
from math import ceil, cos, floor, radians, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from shapely.affinity import affine_transform
from shapely.geometry import Polygon, box
from shapely.ops import polylabel

from nakshabench.config import ASSETS, Config
from nakshabench.schemas import Box, Point, RenderMetadata, Scene

PAPER = (247, 242, 222)
INK = (36, 45, 39)
FRAME = (105, 106, 83)
ROAD = (208, 209, 204)
ACCENT = (139, 67, 44)
BLOCK_COLORS = ("#ede4bf", "#dce5cf", "#eed8bf", "#d5e4e2", "#eed8d2", "#e2dcef",
                "#e4e4ca", "#f0ddbb", "#d3e7d4", "#d9dfe9")
DIGITS = str.maketrans("0123456789", "०१२३४५६७८९")


@lru_cache(maxsize=256)
def _font(size: int, script: str = "latin") -> ImageFont.FreeTypeFont:
    filename = "NotoSansDevanagari-Regular.ttf" if script == "devanagari" else "NotoSans-Regular.ttf"
    return ImageFont.truetype(str(ASSETS / "fonts" / filename), size, layout_engine=ImageFont.Layout.BASIC)


def _polygon(rings: list[list[Point]]) -> Polygon:
    return Polygon(rings[0], rings[1:])


def _paint(draw: ImageDraw.ImageDraw, polygon: Polygon, scale: int,
           fill: str | tuple[int, int, int], outline: tuple[int, int, int] | None = None) -> None:
    for index, ring in enumerate((polygon.exterior, *polygon.interiors)):
        pixels = [(round(x * scale), round(y * scale)) for x, y in ring.coords]
        draw.polygon(pixels, fill=fill if index == 0 else None)
        if outline is not None:
            draw.line(pixels, fill=outline, width=max(1, round(scale * 1.35)), joint="curve")


def _bounds(font: ImageFont.FreeTypeFont, text: str, x: float, y: float,
            scale: int) -> tuple[tuple[int, int], Box]:
    left, top, right, bottom = font.getbbox(text)
    origin = (round(x * scale - (left + right) / 2), round(y * scale - (top + bottom) / 2))
    return origin, (floor((origin[0] + left) / scale), floor((origin[1] + top) / scale),
                    ceil((origin[0] + right) / scale), ceil((origin[1] + bottom) / scale))


def _symbol(draw: ImageDraw.ImageDraw, kind: str, x: float, y: float, scale: int) -> None:
    x, y = round(x * scale), round(y * scale)
    r = 7 * scale
    inner = 3 * scale
    if kind == "well":
        draw.ellipse((x-r, y-r, x+r, y+r), fill=PAPER, outline="#31687c", width=2*scale)
        draw.ellipse((x-inner, y-inner, x+inner, y+inner), fill="#31687c")
    elif kind == "temple":
        draw.polygon(((x, y-r), (x+r, y+r), (x-r, y+r)), fill=ACCENT)
        draw.line(((x, y), (x, y+inner)), fill=PAPER, width=scale)
    else:
        draw.rectangle((x-r, y-r, x+r, y+r), fill="#4a5d46")
        draw.line(((x-inner, y), (x+inner, y)), fill=PAPER, width=scale)
        draw.line(((x, y-inner), (x, y+inner)), fill=PAPER, width=scale)


def _degrade(image: Image.Image, level: int, seed: int) -> Image.Image:
    if not level:
        return image
    rng = np.random.default_rng(seed ^ 0xCADA57)
    pixels = np.array(image.filter(ImageFilter.GaussianBlur(.48 + .12 * level)), dtype=np.float32)
    if level >= 2:
        pixels *= np.array([1, .976, .908], dtype=np.float32)
    pixels += rng.normal(0, 1.85 + 1.05 * level, (*pixels.shape[:2], 1)).astype(np.float32)
    if level == 3:
        height, width = pixels.shape[:2]
        for horizontal in (True, False):
            size = height if horizontal else width
            fold = int(rng.integers(size // 4, size * 3 // 4))
            indices = np.arange(size)
            shade = 13 * np.exp(-((indices - fold) / 3.2) ** 2)
            highlight = 7 * np.exp(-((indices - fold - 4) / 2.5) ** 2)
            effect = (highlight - shade).astype(np.float32)
            pixels += effect[:, None, None] if horizontal else effect[None, :, None]
    image = Image.fromarray(np.clip(pixels, 0, 255).astype(np.uint8))
    if level >= 2:
        encoded = BytesIO()
        image.save(encoded, format="JPEG", quality=74, optimize=False, subsampling=0)
        encoded.seek(0)
        with Image.open(encoded) as decoded:
            return decoded.convert("RGB")
    return image


def render_scene(scene: Scene, config: Config, path: Path) -> RenderMetadata:
    size, ss = config.image_px, config.supersampling
    unit = size / 1024
    θ = radians(scene.rotation)
    pixel_scale = 1 / scene.metres_per_pixel
    a, b = cos(θ) * pixel_scale, -sin(θ) * pixel_scale
    c, d = -sin(θ) * pixel_scale, -cos(θ) * pixel_scale
    bounds = affine_transform(_polygon(scene.boundary), (a, b, c, d, 0, 0)).bounds
    transform = (a, b, c, d, size / 2 - (bounds[0] + bounds[2]) / 2,
                 .499 * size - (bounds[1] + bounds[3]) / 2)
    image = Image.new("RGB", (size * ss, size * ss), PAPER)
    draw = ImageDraw.Draw(image)

    def line(points: list[Point], fill: tuple[int, int, int] = FRAME, width: int = 1) -> None:
        draw.line([(round(x * unit * ss), round(y * unit * ss)) for x, y in points],
                  fill=fill, width=max(1, round(width * unit * ss)))

    def text(x: float, y: float, value: str, height: int, color: tuple[int, int, int] = INK,
             anchor: str = "lt") -> None:
        draw.text((round(x * unit * ss), round(y * unit * ss)), value,
                  font=_font(round(height * unit * ss)), fill=color, anchor=anchor)

    line([(34, 34), (990, 34), (990, 990), (34, 990), (34, 34)])
    text(64, 53, "VILLAGE CADASTRAL SURVEY", 15, FRAME)
    text(64, 78, scene.name, 38)
    line([(63, 124), (960, 124)])
    line([(63, 870), (960, 870)])
    text(64, 957, "NakshaBench synthetic map", 13, FRAME)
    text(960, 957, scene.map_id.upper(), 13, FRAME, "rt")

    plot_polygons = {plot.id: affine_transform(_polygon(plot.polygon), transform) for plot in scene.plots}
    block_polygons = {block.id: affine_transform(_polygon(block.polygon), transform) for block in scene.blocks}
    _paint(draw, affine_transform(_polygon(scene.boundary), transform), ss, "#e6e1cb", FRAME)
    for block in scene.blocks:
        _paint(draw, block_polygons[block.id], ss, BLOCK_COLORS[(ord(block.id) - 65) % len(BLOCK_COLORS)])
    for road in scene.roads:
        _paint(draw, affine_transform(_polygon(road), transform), ss, ROAD, FRAME)
    for plot in scene.plots:
        _paint(draw, plot_polygons[plot.id], ss, BLOCK_COLORS[(ord(plot.block) - 65) % len(BLOCK_COLORS)], INK)

    legend = tuple(round(x * unit) for x in (580, 887, 960, 943))
    draw.rectangle(tuple(x * ss for x in legend), outline=FRAME, width=ss)
    for index, kind in enumerate(("well", "temple", "school")):
        x = 605 + index * 119
        _symbol(draw, kind, x * unit, 915 * unit, ss)
        text(x + 14, 908, kind.capitalize(), 16)

    x, y = 917, 87
    dx, dy = -sin(θ), -cos(θ)
    line([(x - 19 * dx, y - 19 * dy), (x + 31 * dx, y + 31 * dy)], INK, 2)
    points = [(x + 31 * dx, y + 31 * dy), (x + 13 * dx - 7 * dy, y + 13 * dy + 7 * dx),
              (x + 13 * dx + 7 * dy, y + 13 * dy - 7 * dx)]
    draw.polygon([(round(px * unit * ss), round(py * unit * ss)) for px, py in points], fill=ACCENT)
    text(x - 42, y - 6, "N", 21, INK, "mt")

    x, y = 64, 917
    length = scene.scale_m / scene.metres_per_pixel / unit
    line([(x, y), (x + length, y)], INK, 4)
    for offset in (0, length / 2, length):
        line([(x + offset, y - 6), (x + offset, y + 6)], INK, 2)
    text(x, y + 12, "0", 13, FRAME, "mt")
    text(x + length, y + 12, f"{scene.scale_m} m", 13, FRAME, "mt")

    symbol_boxes: dict[str, Box] = {}
    for symbol in scene.symbols:
        sx, sy = symbol.point
        x, y = a * sx + b * sy + transform[4], c * sx + d * sy + transform[5]
        symbol_boxes[symbol.kind] = (floor(x - 8), floor(y - 8), ceil(x + 8), ceil(y + 8))
        _symbol(draw, symbol.kind, x, y, ss)

    label_boxes: dict[int, Box] = {}
    label_sizes: dict[int, int] = {}
    low, high = config.font_sizes[scene.knobs.label_px_tier]
    occupied = [box(*bounds) for bounds in [legend, *symbol_boxes.values()]]
    for plot in scene.plots:
        polygon = plot_polygons[plot.id]
        pole = polylabel(polygon, tolerance=.45)
        script = scene.knobs.script
        number = str(plot.label)
        if script == "devanagari":
            number = number.translate(DIGITS)
        sized_fonts = []
        for nominal in range(round(high * 1.8), low - 1, -1):
            font = _font(nominal * ss, script)
            _, top, _, bottom = font.getbbox(number)
            glyph_height = (bottom - top) // ss
            if low <= glyph_height <= high:
                sized_fonts.append((font, glyph_height))

        span = pole.distance(polygon.boundary)
        offsets = [(0., 0.), (-.6, 0.), (.6, 0.), (0., -.6), (0., .6),
                   (-.55, -.55), (.55, -.55), (-.55, .55), (.55, .55)]
        for font, glyph_height in sized_fonts:
            placed = False
            for dx, dy in offsets:
                origin, bbox = _bounds(font, number, pole.x + dx * span, pole.y + dy * span, ss)
                envelope = box(*bbox).buffer(config.label_margin_px, join_style="mitre")
                if polygon.covers(envelope) and not any(envelope.intersects(area) for area in occupied):
                    draw.text(origin, number, font=font, fill=INK)
                    label_boxes[plot.id] = bbox
                    label_sizes[plot.id] = glyph_height
                    occupied.append(envelope)
                    placed = True
                    break
            if placed:
                break

    # Place block identifiers where they cannot compete with survey numbers.
    block_boxes: dict[str, Box] = {}
    for block in scene.blocks:
        polygon = block_polygons[block.id]
        left, top, right, bottom = polygon.bounds
        if right - left < 17 or bottom - top < 17:
            continue
        font = _font(round(22 * unit * ss))
        center = polygon.centroid
        sample = [(x, y) for y in np.linspace(top + 8, bottom - 8, 13)
                  for x in np.linspace(left + 8, right - 8, 13)]
        sample.sort(key=lambda point: (point[0] - center.x) ** 2 + (point[1] - center.y) ** 2)
        for x, y in sample:
            origin, bbox = _bounds(font, block.id, x, y, ss)
            badge = box(*bbox).buffer(6, join_style="mitre")
            if polygon.covers(badge) and not any(badge.intersects(area) for area in occupied):
                draw.rounded_rectangle(tuple(round(v * ss) for v in badge.bounds), radius=4 * ss,
                                       fill="#f7f2de", outline=ACCENT, width=ss)
                draw.text(origin, block.id, font=font, fill=ACCENT)
                occupied.append(badge)
                block_boxes[block.id] = bbox
                break

    image = image.resize((size, size), Image.Resampling.LANCZOS)
    dark_pixels = {}
    greys = np.asarray(image.convert("L"))
    for label, (x1, y1, x2, y2) in label_boxes.items():
        dark_pixels[label] = int(np.count_nonzero(greys[y1:y2, x1:x2] < 100))
    path.parent.mkdir(parents=True, exist_ok=True)
    _degrade(image, scene.knobs.degradation, scene.seed).save(path, format="PNG", compress_level=6)
    polygons = {key: [[(round(x, 5), round(y, 5)) for x, y in ring.coords]
                      for ring in (polygon.exterior, *polygon.interiors)]
                for key, polygon in plot_polygons.items()}
    return RenderMetadata(polygons=polygons, label_boxes=label_boxes, label_sizes=label_sizes,
                          symbol_boxes=symbol_boxes, block_boxes=block_boxes, legend_box=legend, transform=transform,
                          north_arrow_angle=(-scene.rotation) % 360, dark_pixels=dark_pixels)
