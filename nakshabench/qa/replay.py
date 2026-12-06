"""Recheck a frozen benchmark and replay accepted tasks through both validators."""
from dataclasses import dataclass
from pathlib import Path

from nakshabench.config import Config
from nakshabench.io import read_json, read_jsonl, write_json
from nakshabench.qa.checks import file_manifest, label_checks, symbol_failures
from nakshabench.qa.guarantees import map_guarantee_issues
from nakshabench.schemas import RenderMetadata, Scene, Task
from nakshabench.verifier import Verifier


@dataclass
class MapEvidence:
    scene: Scene
    metadata: RenderMetadata
    image: Path

    @classmethod
    def load(cls, root: Path, task: Task) -> "MapEvidence":
        return cls(Scene.model_validate(read_json(root / task.scene_path)),
                   RenderMetadata.model_validate(read_json(root / "metadata" / f"{task.map_id}.json")),
                   root / task.image_path)


def render_issues(task: Task, labels: dict[int, str | None], symbols: list[str]) -> list[str]:
    required = task.plot_ids + ([task.naive_answer] if task.is_north_probe else [])
    return [f"symbol_outside_host:{symbol}" for symbol in symbols] + [
        reason for key in required if (reason := labels.get(key, "missing_plot"))]


def replay_tasks(root: Path, config: Config) -> dict:
    checks = {}
    failures = []
    accepted = read_jsonl(root / "tasks.jsonl")
    agreed = passed = 0
    for row in accepted:
        task = Task.model_validate(row)
        if task.map_id not in checks:
            evidence = MapEvidence.load(root, task)
            checks[task.map_id] = (Verifier(evidence.scene.model_dump(mode="json"), config.model_dump()),
                                   label_checks(evidence.scene, evidence.metadata, config),
                                   symbol_failures(evidence.scene, evidence.metadata),
                                   map_guarantee_issues(evidence.scene, evidence.metadata, evidence.image))
        verifier, labels, symbols, guarantees = checks[task.map_id]
        answer, naive = verifier.recompute(row)
        matches = (answer, naive) == (task.answer, task.naive_answer)
        issues = render_issues(task, labels, symbols) + guarantees
        agreed += matches
        passed += not issues
        if not matches or issues:
            failures.append({"task_id": task.task_id, "verified_answer": answer,
                             "verified_naive_answer": naive, "matched": matches, "render_issues": issues})
    return {"checked": len(accepted), "verifier_agreed": agreed, "render_passed": passed, "failures": failures}


def verify_reproduction(frozen: Path, generated: Path) -> int:
    """Check actual file bytes, including the determinism record after replay passes."""
    expected = (frozen / "manifest.sha256").read_text(encoding="utf-8")
    if expected != file_manifest(frozen):
        raise ValueError("The frozen dataset fails its own manifest")
    summary_relative = "validation/validation_summary.json"
    observed = file_manifest(generated)
    expected_files = {name: digest for digest, name in (line.split("  ", 1) for line in expected.splitlines())}
    actual_files = {name: digest for digest, name in (line.split("  ", 1) for line in observed.splitlines())}
    different = sorted(name for name in expected_files.keys() | actual_files.keys()
                       if name != summary_relative and expected_files.get(name) != actual_files.get(name))
    if different:
        raise ValueError(f"{len(different)} frozen files differ: {', '.join(different[:12])}")
    summary_path = generated / summary_relative
    summary = read_json(summary_path)
    summary["determinism"] = {"status": "pass", "matching_files": len(actual_files),
                              "excluded": ["run_info.json", "manifest.sha256"]}
    write_json(summary_path, summary)
    observed = file_manifest(generated)
    if expected != observed:
        raise ValueError("The regenerated validation summary differs from the frozen record")
    (generated / "manifest.sha256").write_text(observed, encoding="utf-8", newline="\n")
    return len(expected_files)
