"""Generator-side geometry and candidate construction."""
from dataclasses import dataclass
from itertools import combinations
from pathlib import PurePosixPath

import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union

from nakshabench.config import Config
from nakshabench.schemas import Answer, RenderMetadata, Scene, Task


def polygon(rings: list[list[tuple[float, float]]]) -> Polygon:
    return Polygon(rings[0], rings[1:])


def difficulty(scene: Scene, config: Config) -> float:
    knobs = scene.knobs
    count = list(config.plot_counts).index(knobs.plot_count_tier) / max(1, len(config.plot_counts) - 1)
    size = list(config.font_sizes).index(knobs.label_px_tier) / max(1, len(config.font_sizes) - 1)
    rotation = int(knobs.rotation == "rotated")
    degradation = knobs.degradation / max(1, max(config.degradation_levels))
    script = int(knobs.script == "devanagari")
    return round((count + size + rotation + degradation + script) / 5, 4)


@dataclass(frozen=True)
class Rejection:
    task_id: str
    family: str
    map_id: str
    reason: str


class Context:
    def __init__(self, scene: Scene, metadata: RenderMetadata, config: Config) -> None:
        self.scene = scene
        self.metadata = metadata
        self.config = config
        self.rng = np.random.default_rng(scene.seed ^ 0xA110)
        self.plots = {plot.id: polygon(plot.polygon) for plot in scene.plots}
        self.labels = {plot.id: plot.label for plot in scene.plots}
        self.areas = {key: geometry.area for key, geometry in self.plots.items()}
        self.visible = sorted(metadata.label_boxes)
        self.centroids = {key: shape.centroid for key, shape in self.plots.items()}
        self.roads = unary_union([polygon(rings) for rings in scene.roads])
        self.edges = {key: {} for key in self.plots}
        for a, b in combinations(self.plots, 2):
            first, second = self.plots[a], self.plots[b]
            if first.intersects(second):
                edge = first.boundary.intersection(second.boundary)
                if edge.length:
                    self.edges[a][b] = edge
                    self.edges[b][a] = edge
        self.neighbours = {key: [other for other, edge in edges.items() if edge.length >= config.adjacent_m]
                           for key, edges in self.edges.items()}
        self.score = difficulty(scene, config)

    def reject(self, family: str, key: str, reason: str) -> Rejection:
        return Rejection(f"{self.scene.map_id}-{self.scene.seed:08x}-{family}-{key}", family, self.scene.map_id, reason)

    def task(self, family: str, key: str, question: str, answer_type: str, answer: Answer,
             plot_ids: list[int], **fields: object) -> Task:
        if self.scene.knobs.script == "devanagari":
            question += " Plot numbers on the map are written in Devanagari numerals."
        question += " " + {
            "plot_id": "Reply with only the plot number.",
            "integer": "Reply with only a whole number.",
            "yes_no": "Reply with only yes or no.",
            "choice": "Reply with only the letter A, B, C, or D.",
        }[answer_type]
        return Task(task_id=f"{self.scene.map_id}-{self.scene.seed:08x}-{family}-{key}", map_id=self.scene.map_id, family=family,
                    image_path=str(PurePosixPath("images", f"{self.scene.map_id}.png")),
                    scene_path=str(PurePosixPath("scenes", f"{self.scene.map_id}.json")),
                    question=question, answer_type=answer_type, answer=answer, knobs=self.scene.knobs,
                    difficulty_score=self.score, generator_version=self.scene.generator_version,
                    seed=self.scene.seed, plot_ids=plot_ids, visible_labels=self.visible, **fields)

    def edge_ambiguous(self, plot: int) -> bool:
        low, high = self.config.ambiguous_edge_m
        return any(low <= edge.length <= high for edge in self.edges[plot].values())
