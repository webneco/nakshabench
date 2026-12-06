"""Persistent request ledger and JSONL response cache."""
from collections import Counter
from contextlib import contextmanager
import json
import logging
import os
from pathlib import Path
from threading import Lock
from typing import Any, Iterator

from nakshabench.io import encode_json
from nakshabench.schemas import Result


@contextmanager
def exclusive_run(directory: Path) -> Iterator[None]:
    """One evaluator per result directory, with an OS-released lock."""
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".evaluation.lock").open("a+", encoding="utf-8", newline="\n") as handle:
        if os.name == "nt":
            import msvcrt

            if handle.tell() == 0:
                handle.write("0")
                handle.flush()
            handle.seek(0)
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise RuntimeError(f"An evaluator already owns {directory}") from exc
            try:
                yield
            finally:
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise RuntimeError(f"An evaluator already owns {directory}") from exc
            yield


def _journal(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    content = path.read_text(encoding="utf-8")
    if content and not content.endswith("\n"):
        # A partial last line can remain after a killed worker. Charge the
        # budget for every complete attempt record before making new calls.
        cutoff = content.rfind("\n") + 1
        logging.warning("Repairing incomplete final JSONL line in %s", path)
        damaged = content[cutoff:]
        try:
            json.loads(damaged)
        except json.JSONDecodeError:
            content = content[:cutoff]
        else:
            content += "\n"
        path.write_text(content, encoding="utf-8", newline="\n")
    return [json.loads(line) for line in content.split("\n") if line]


def _append(path: Path, row: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(encode_json(row) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


class Cache:
    def __init__(self, directory: Path) -> None:
        self.response_path = directory / "response_cache.jsonl"
        self.attempt_path = directory / "attempts.jsonl"
        self.records = {tuple(row["key"]): row["result"] for row in _journal(self.response_path)}
        attempts = _journal(self.attempt_path)
        self.counts = Counter((row["provider"], row["model_id"]) for row in attempts)
        self.mode_counts = Counter((row["provider"], row["model_id"], row["mode"]) for row in attempts)
        self.lock = Lock()

    def budget_for_mode(self, provider: str, model_id: str, mode: str, limit: int) -> int:
        with self.lock:
            other_attempts = self.counts[provider, model_id] - self.mode_counts[provider, model_id, mode]
            return max(0, limit - other_attempts)

    def get(self, key: tuple[str, ...]) -> Result | None:
        with self.lock:
            row = self.records.get(key)
            return Result.model_validate(row).model_copy(update={"cached": True}) if row else None

    def start_attempt(self, provider: str, model_id: str, limit: int, task_id: str, mode: str) -> bool:
        with self.lock:
            identity = provider, model_id
            if self.counts[identity] >= limit:
                return False
            _append(self.attempt_path, {"provider": provider, "model_id": model_id,
                                       "task_id": task_id, "mode": mode, "attempt": self.counts[identity] + 1})
            self.counts[identity] += 1
            self.mode_counts[provider, model_id, mode] += 1
            return True

    def put(self, key: tuple[str, ...], result: Result) -> None:
        with self.lock:
            row = result.model_dump(mode="json")
            _append(self.response_path, {"key": key, "result": row})
            self.records[key] = row
