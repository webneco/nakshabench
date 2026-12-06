"""Configuration and installed asset paths."""
import sys
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

SOURCE_ROOT = Path(__file__).resolve().parent.parent
ASSETS = SOURCE_ROOT if (SOURCE_ROOT / "config" / "default.yaml").is_file() else Path(sys.prefix) / "share" / "nakshabench"
DEFAULT_CONFIG = ASSETS / "config" / "default.yaml"


class TokenPrices(BaseModel):
    input_usd_per_token: float = Field(ge=0)
    output_usd_per_token: float = Field(ge=0)


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seed: int
    n_maps: int = Field(ge=1)
    n_tasks: int = Field(ge=1)
    candidate_multiplier: int = Field(ge=1)
    plot_counts: dict[str, tuple[int, int]]
    font_sizes: dict[str, tuple[int, int]]
    script_levels: list[str]
    degradation_levels: list[int]
    width_m: tuple[int, int]
    roads: tuple[int, int]
    road_width_m: tuple[int, int]
    lloyd_steps: int
    grid_m: float
    minimum_area_m2: float
    minimum_width_m: float
    image_px: int
    supersampling: int
    label_margin_px: int
    rotation_deg: tuple[int, int]
    scale_m: list[int]
    adjacent_m: float
    ambiguous_edge_m: tuple[float, float]
    ambiguous_road_m: tuple[float, float]
    area_ratio: float
    scale_min_m: float
    scale_factors: list[float]
    scale_round_m: int
    scale_option_gap: float
    direction_inner_deg: float
    direction_outer_deg: float
    block_bounds: tuple[int, int]
    adjacency_bounds: tuple[int, int]
    hamming_min: int
    balance_min: float
    max_label_area_correlation: float
    min_rotated_direction: float
    min_ignored_north_candidates: int = Field(default=0, ge=0)
    naive_probe_weight: float = Field(ge=0)
    max_verifier_disagreement: float
    prompt_version: str
    max_calls_per_model: int = Field(ge=1)
    max_best_guess_calls: int = Field(default=220, ge=1)
    concurrency: int = Field(ge=1)
    requests_per_second: float = Field(gt=0)
    retries: int = Field(ge=0)
    provider_failure_streak: int = Field(default=3, ge=1)
    timeout_seconds: float = Field(gt=0)
    max_output_tokens: int = Field(ge=1)
    anthropic_effort: Literal["low", "medium", "high", "xhigh", "max"] | None = None
    temperature_zero_exceptions: list[str] = Field(default_factory=list)
    models: dict[str, list[str]]
    blind_model: str | None
    token_prices: dict[str, TokenPrices] = Field(default_factory=dict)
    script_misreads: dict[str, list[str]]

    @property
    def full_design(self) -> bool:
        return self.n_maps >= 12 and self.n_tasks >= 56

    @property
    def north_probe_minimum(self) -> int:
        return self.min_ignored_north_candidates if self.full_design else 0

    @model_validator(mode="after")
    def validate_models(self) -> "Config":
        if set(self.models) - {"gemini", "openai", "anthropic", "openrouter"}:
            raise ValueError("Unknown model provider")
        identities = [model for models in self.models.values() for model in models]
        if len(identities) != len(set(identities)):
            raise ValueError("Model IDs must be unique across providers")
        if self.blind_model is not None and self.blind_model not in identities:
            raise ValueError("blind_model must be listed under models")
        return self


def load_config(path: Path = DEFAULT_CONFIG, **overrides: int | None) -> Config:
    values = yaml.safe_load(path.read_text(encoding="utf-8"))
    values.update({name: value for name, value in overrides.items() if value is not None})
    return Config.model_validate(values)
