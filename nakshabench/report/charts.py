"""Generate consistently styled, embeddable evaluation figures."""
from base64 import b64encode
from io import BytesIO
import struct
import zlib

import matplotlib

matplotlib.use("Agg")
from matplotlib import font_manager, pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np
from PIL import Image

from nakshabench.config import ASSETS
from nakshabench.schemas import Result, Task

COLORS = ("#25594b", "#a34f32", "#416b93", "#886442", "#7b537d", "#5c7544", "#a03f5a", "#606d78")
FAMILY_NAMES = {
    "label_symbol": "Find symbol", "adjacency_count": "Count neighbours", "area_compare": "Compare areas",
    "road_access": "Road access", "scale_length": "Measure edge", "direction": "True direction",
    "block_count": "Count block",
}
KNOB_NAMES = {"plot_count_tier": "Plot count", "label_px_tier": "Label size", "rotation": "North rotation",
              "degradation": "Scan degradation", "script": "Numeral script"}


def plot_style() -> None:
    path = ASSETS / "fonts" / "NotoSans-Regular.ttf"
    font_manager.fontManager.addfont(path)
    plt.rcParams.update({"font.family": font_manager.FontProperties(fname=path).get_name(),
                         "text.color": "#25382c", "axes.labelcolor": "#25382c",
                         "xtick.color": "#354438", "ytick.color": "#354438",
                         "axes.edgecolor": "#c5bda8", "axes.facecolor": "#fbf7eb",
                         "figure.facecolor": "#fbf7eb", "font.size": 10})


def _png_chunk(tag: bytes, data: bytes) -> bytes:
    check = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", check)


def png_bytes(image: Image.Image) -> bytes:
    """Encode RGB pixels with the stdlib compressor.

    Pillow's PNG writer does not produce the same bytes on the Windows wheel and on Debian.
    """
    rgb = image.convert("RGB")
    width, height = rgb.size
    raw = rgb.tobytes()
    stride = width * 3
    rows = b"".join(b"\x00" + raw[offset:offset + stride] for offset in range(0, len(raw), stride))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", header)
            + _png_chunk(b"IDAT", zlib.compress(rows, 9)) + _png_chunk(b"IEND", b""))


def _embed(fig: plt.Figure) -> str:
    buffer = BytesIO()
    fig.savefig(buffer, format="png", dpi=132, bbox_inches="tight", pad_inches=.16)
    plt.close(fig)
    buffer.seek(0)
    with Image.open(buffer) as image:
        encoded = png_bytes(image)
    return "data:image/png;base64," + b64encode(encoded).decode("ascii")


def _point(tasks: list[Task], results: dict[str, Result]) -> float:
    available = [results[task.task_id].correct for task in tasks if task.task_id in results]
    return sum(available) / len(available) if available else float("nan")


def family_chart(tasks: list[Task], series: dict[str, dict[str, Result]], chance: dict) -> str:
    families = [family for family in FAMILY_NAMES if any(task.family == family for task in tasks)]
    fig, ax = plt.subplots(figsize=(10.5, 4.7), layout="constrained")
    x = np.arange(len(families))
    width = .75 / max(1, len(series))
    for index, (name, results) in enumerate(series.items()):
        values = [_point([task for task in tasks if task.family == family], results) for family in families]
        ax.bar(x + (index - (len(series) - 1) / 2) * width, values, width * .93,
               color=COLORS[index % len(COLORS)], label=name, zorder=3)
    marks = [chance.get(family, np.nan) for family in families]
    ax.scatter(x, marks, marker="_", s=460, linewidths=2.6, color="#1e3028", label="Analytical chance", zorder=4)
    ax.set_xticks(x, labels=[FAMILY_NAMES[family].replace(" ", "\n", 1) for family in families])
    ax.set(ylabel="Accuracy", ylim=(0, 1.08))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.grid(axis="y", alpha=.25, zorder=0)
    ax.legend(loc="upper center", bbox_to_anchor=(.5, 1.15), ncols=min(4, len(series) + 1),
              frameon=False, fontsize=9)
    return _embed(fig)


def heatmap(tasks: list[Task], results: dict[str, Result], name: str, tiers: list[str]) -> str:
    families = [family for family in FAMILY_NAMES if any(task.family == family for task in tasks)]
    matrix = np.array([[_point([task for task in tasks if task.family == family
                               and task.knobs.plot_count_tier == tier], results)
                        for tier in tiers] for family in families])
    fig, ax = plt.subplots(figsize=(5.5, 3.85), layout="constrained")
    heat = ax.imshow(matrix, vmin=0, vmax=1, cmap="YlGn", aspect="auto")
    for (row, column), rate in np.ndenumerate(matrix):
        label = "n/a" if np.isnan(rate) else f"{rate:.0%}"
        ax.text(column, row, label, fontsize=10, ha="center", va="center",
                color="#fffdf4" if rate > .67 else "#172720")
    ax.set_xticks(np.arange(len(tiers)), labels=[tier.title() for tier in tiers])
    ax.set_yticks(np.arange(len(families)), labels=[FAMILY_NAMES[family] for family in families])
    ax.set(xlabel="Plot count tier", title=name)
    fig.colorbar(heat, ax=ax, fraction=.05, format=PercentFormatter(1))
    return _embed(fig)


def knob_chart(tasks: list[Task], series: dict[str, dict[str, Result]], knob_levels: dict) -> str:
    fig, axes = plt.subplots(2, 3, figsize=(11.3, 6.3), sharey=True, layout="constrained")
    for ax, (field, values) in zip(axes.flat, knob_levels.items()):
        for index, (name, results) in enumerate(series.items()):
            rate = [_point([task for task in tasks if getattr(task.knobs, field) == level], results)
                    for level in values]
            ax.plot(range(len(values)), rate, marker="o", linewidth=2, markersize=4,
                    label=name, color=COLORS[index % len(COLORS)])
        ax.set_xticks(range(len(values)), labels=[str(level).title() for level in values])
        ax.set(title=KNOB_NAMES[field], ylim=(-.03, 1.04))
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.grid(axis="y", alpha=.25)
    axes[0, 0].set_ylabel("Accuracy")
    axes[1, 0].set_ylabel("Accuracy")
    axes[1, 2].axis("off")
    handles, names = axes[0, 0].get_legend_handles_labels()
    if handles:
        axes[1, 2].legend(handles, names, frameon=False, loc="center")
    return _embed(fig)
