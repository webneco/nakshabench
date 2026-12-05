"""Normalize model and human answers to a common typed representation."""
import re

from nakshabench.schemas import Answer

_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_YES = ("yes", "true", "y", "affirmative", "haan", "हाँ", "हां")
_NO = ("no", "false", "n", "negative", "nahin", "नहीं", "नही")
_MARKER = re.compile(r"\banswer\s*:", re.IGNORECASE)
_NUMBER = re.compile(r"(?<![\w\-/])(?<!\d\.)\d+(?![\w\-/])(?!\.\d)", re.ASCII)
_YES_NO = re.compile(r"(?<!\w)(" + "|".join(_YES + _NO) + r")(?!\w)", re.IGNORECASE)
_CHOICE = re.compile(r"(?<!\w)(?:\[([A-Da-d])\]|\(([A-Da-d])\)|([A-D]))(?!\w)")
_SINGLE_CHOICE = re.compile(r"\s*[*`_]*\s*\(?\[?([A-Da-d])\]?\)?\s*[.!)*`_]*\s*\Z")


def parse_answer(response: str, answer_type: str) -> Answer | None:
    text = response.translate(_DIGITS).strip()
    markers = list(_MARKER.finditer(text))
    if markers:
        text = text[markers[-1].end():].strip()
        lines = [line for line in text.splitlines() if line.strip()]
        if lines:
            text = lines[0]
    if answer_type in {"integer", "plot_id"}:
        numbers = _NUMBER.findall(text.rstrip("."))
        return int(numbers[-1]) if numbers else None
    if answer_type == "yes_no":
        matches = _YES_NO.findall(text.casefold())
        return ("yes" if matches[-1] in _YES else "no") if matches else None
    if answer_type == "choice":
        single = _SINGLE_CHOICE.fullmatch(text)
        if single:
            return single[1].upper()
        choice = _CHOICE.findall(text)
        return next(group for group in choice[-1] if group).upper() if choice else None
    raise ValueError(f"Unknown answer type {answer_type!r}")
