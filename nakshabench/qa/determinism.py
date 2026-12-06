"""Compare regenerated benchmark content across operating systems."""
from hashlib import sha256
from pathlib import Path

from PIL import Image

from nakshabench.io import read_json, read_jsonl

METADATA_DECIMALS = 6


def _round_metadata(value):
    if isinstance(value, dict):
        return {key: _round_metadata(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_round_metadata(item) for item in value]
    if isinstance(value, float):
        return round(value, METADATA_DECIMALS)
    return value


def _answers(directory: Path) -> dict:
    rows = read_jsonl(directory / "tasks.jsonl")
    answers = {row["task_id"]: row["answer"] for row in rows}
    if len(answers) != len(rows):
        raise ValueError(f"Duplicate task IDs in {directory}")
    return answers


def compare_datasets(reference: Path, regenerated: Path) -> dict:
    answers = _answers(reference)
    if answers != _answers(regenerated):
        raise ValueError("Cross-platform task IDs or answers differ")

    for directory, pattern in (("images", "*.png"), ("metadata", "*.json")):
        expected = {path.name for path in (reference / directory).glob(pattern)}
        actual = {path.name for path in (regenerated / directory).glob(pattern)}
        if not expected or expected != actual:
            raise ValueError(f"Cross-platform {directory} file lists differ")

    images = sorted((reference / "images").glob("*.png"))
    for path in images:
        with Image.open(path) as left, Image.open(regenerated / "images" / path.name) as right:
            if left.size != right.size or left.convert("RGBA").tobytes() != right.convert("RGBA").tobytes():
                raise ValueError(f"Cross-platform decoded pixels differ for {path.name}")

    metadata = sorted((reference / "metadata").glob("*.json"))
    for path in metadata:
        other = regenerated / "metadata" / path.name
        if _round_metadata(read_json(path)) != _round_metadata(read_json(other)):
            raise ValueError(f"Cross-platform metadata differs for {path.name}")

    return {"status": "pass", "tasks": len(answers), "decoded_images": len(images),
            "metadata_files": len(metadata), "metadata_decimals": METADATA_DECIMALS,
            "tasks_sha256": sha256((reference / "tasks.jsonl").read_bytes()).hexdigest()}
