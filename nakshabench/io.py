"""Stable UTF-8 dataset serialization."""
import json
from pathlib import Path
from typing import Any, Iterable

from pydantic import BaseModel


def _json_ready(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(mode="json")
    return value


def encode_json(value: Any, *, indent: int | None = None) -> str:
    """Retain Unicode answer text while escaping the two restricted dash characters."""
    encoded = json.dumps(_json_ready(value), ensure_ascii=False, sort_keys=True, indent=indent)
    return encoded.replace("\u2013", r"\u2013").replace("\u2014", r"\u2014")


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(encode_json(value, indent=2) + "\n", encoding="utf-8", newline="\n")


def write_jsonl(path: Path, values: Iterable[Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for value in values:
            handle.write(encode_json(value) + "\n")


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").split("\n") if line.strip()]
