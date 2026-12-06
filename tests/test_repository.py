"""Check repository text and mandatory attribution rules."""
import ast
from pathlib import Path
import re
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
DASHES = frozenset(("\u2013", "\u2014"))
SECRET_PATTERN = (
    "sk-(proj-|ant-|or-v1-)?[[:alnum:]_-]{24,}|"
    "AIza[[:alnum:]_-]{35}|gh[pousr]_[[:alnum:]_]{32,}|"
    "(GEMINI|OPENAI|ANTHROPIC|OPENROUTER)_API_KEY=[[:alnum:]_-]{16,}"
)


def _git(*args: str, allowed: tuple[int, ...] = (0,)) -> str:
    process = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, encoding="utf-8")
    assert process.returncode in allowed, process.stderr
    return process.stdout


def test_explicit_utf8() -> None:
    for parent in ("nakshabench", "scripts", "tests"):
        for path in (ROOT / parent).rglob("*.py"):
            for call in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if not isinstance(call, ast.Call):
                    continue
                name = call.func.attr if isinstance(call.func, ast.Attribute) else getattr(call.func, "id", "")
                if name not in {"open", "read_text", "write_text"}:
                    continue
                if isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name):
                    if call.func.value.id == "Image":
                        continue
                assert any(keyword.arg == "encoding" and isinstance(keyword.value, ast.Constant)
                           and keyword.value.value == "utf-8" for keyword in call.keywords), (path, call.lineno)


@pytest.mark.skipif(not (ROOT / ".git").exists(), reason="Requires a Git checkout")
def test_tracked_text_and_history() -> None:
    for name in _git("ls-files", "-z").strip("\0").split("\0"):
        path = ROOT / name
        data = path.read_bytes()
        if b"\0" in data:
            continue
        text = data.decode("utf-8")
        assert not DASHES.intersection(text), name
    revisions = _git("rev-list", "--all").splitlines()
    assert not _git("grep", "-I", "-l", "-z", "-E", "-e", SECRET_PATTERN, allowed=(0, 1))
    assert not _git("grep", "-I", "-l", "-z", "-E", "-e", SECRET_PATTERN, *revisions, allowed=(0, 1))
    messages = _git("log", "--all", "--format=%B")
    forbidden = r"Co-authored-by|Generated (with|by)|Codex|OpenAI|ChatGPT|\bClaude\b|\bAI\b"
    assert not re.search(forbidden, messages, re.IGNORECASE)
    assert not DASHES.intersection(messages)
    identities = _git("log", "origin/main..HEAD", "--format=%an%x00%ae%x00%cn%x00%ce").splitlines()
    identity = ("Aditya Vikram Singh", "webnecothemes@gmail.com")
    assert all(tuple(line.split("\0")) == identity * 2 for line in identities)
