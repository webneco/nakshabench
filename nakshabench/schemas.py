"""Portable benchmark records."""
from pydantic import BaseModel, Field

Point = tuple[float, float]
Ring = list[Point]
Polygon = list[Ring]
Box = tuple[int, int, int, int]
Answer = int | str


class Knobs(BaseModel):
    plot_count_tier: str
    label_px_tier: str
    rotation: str
    degradation: int
    script: str


class Plot(BaseModel):
    id: int
    label: int
    block: str
    polygon: Polygon


class Block(BaseModel):
    id: str
    polygon: Polygon
    members: list[int]


class Symbol(BaseModel):
    kind: str
    plot_id: int
    point: Point


class Scene(BaseModel):
    map_id: str
    name: str
    seed: int
    generator_version: str = "1.0"
    boundary: Polygon
    plots: list[Plot]
    roads: list[Polygon]
    blocks: list[Block]
    symbols: list[Symbol]
    rotation: float
    scale_m: int
    metres_per_pixel: float
    knobs: Knobs


class RenderMetadata(BaseModel):
    polygons: dict[int, Polygon]
    label_boxes: dict[int, Box]
    label_sizes: dict[int, int]
    symbol_boxes: dict[str, Box]
    block_boxes: dict[str, Box]
    legend_box: Box
    transform: tuple[float, float, float, float, float, float]
    north_arrow_angle: float
    dark_pixels: dict[int, int]


class Task(BaseModel):
    task_id: str
    map_id: str
    family: str
    image_path: str
    scene_path: str
    question: str
    answer_type: str
    choices: dict[str, int] | None = None
    answer: Answer
    tolerance: float | None = None
    naive_answer: int | None = None
    knobs: Knobs
    difficulty_score: float
    checks: dict[str, bool] = Field(default_factory=dict)
    generator_version: str
    seed: int
    plot_ids: list[int] = Field(default_factory=list)
    target: str | None = None
    # Evaluation-only vocabulary derives from the rendered map.
    visible_labels: list[int] = Field(default_factory=list)

    @property
    def is_north_probe(self) -> bool:
        return (
            self.family == "direction"
            and self.naive_answer is not None
            and self.naive_answer != self.answer
            and self.naive_answer in self.visible_labels
        )


class Result(BaseModel):
    task_id: str
    model_id: str
    provider: str
    prompt_version: str
    raw_response: str
    parsed_answer: Answer | None
    correct: bool
    error_type: str | None
    latency_ms: float
    input_tokens: int | None = None
    output_tokens: int | None = None
    cached: bool = False
    error: str | None = None
