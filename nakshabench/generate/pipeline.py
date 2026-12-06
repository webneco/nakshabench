"""Generate, audit and freeze a deterministic benchmark dataset."""
from collections import Counter, defaultdict
from dataclasses import asdict
from datetime import datetime, timezone
from itertools import combinations, islice
from pathlib import Path
import platform
from tempfile import TemporaryDirectory

import numpy as np

from nakshabench.config import Config
from nakshabench.generate.geometry import VILLAGES, generate_scene
from nakshabench.io import read_json, read_jsonl, write_json, write_jsonl
from nakshabench.qa.checks import assert_quality, file_manifest, image_hash, label_checks, summaries, symbol_failures
from nakshabench.qa.determinism import compare_datasets
from nakshabench.render.map_image import render_scene
from nakshabench.schemas import Task
from nakshabench.tasks import FAMILIES
from nakshabench.tasks.common import Context, Rejection
from nakshabench.tasks.sampler import map_plan, oversample, select_tasks
from nakshabench.verifier import Verifier


_DATASET_FILES = {"images", "metadata", "scenes", "validation", "manifest.sha256", "run_info.json", "tasks.jsonl"}


def generate(config: Config, output: Path) -> dict:
    """Publish a generated dataset only after every quality gate passes."""
    output = output.absolute()
    if output.is_symlink() or (output.exists() and not output.is_dir()):
        raise ValueError(f"Expected a dataset directory at {output}")
    if output.exists() and {item.name for item in output.iterdir()} - _DATASET_FILES:
        raise ValueError(f"Choose a dedicated dataset directory. {output} contains unrelated files.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=f".{output.name}-", dir=output.parent) as temporary:
        stage = Path(temporary) / "new"
        backup = Path(temporary) / "previous"
        summary = _generate(config, stage)
        if output.exists():
            output.replace(backup)
        try:
            stage.replace(output)
        except OSError:
            if backup.exists():
                backup.replace(output)
            raise
    return summary


def _generate(config: Config, output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    previous = output / "manifest.sha256"
    rng = np.random.default_rng(config.seed ^ 0xB3AC4)
    villages = rng.permutation(VILLAGES).tolist()
    rejections: list[Rejection] = []
    groups: dict[str, dict[str, list[Task]]] = {family: {} for family in FAMILIES}
    evidence: dict[str, tuple[Verifier, dict, list]] = {}
    hashes = {}
    labels: list[int] = []
    areas: list[float] = []
    visible_total = all_plots = 0
    for index, knobs in enumerate(map_plan(config), 1):
        map_id = f"map-{index:03}"
        scene = generate_scene(map_id, int(rng.integers(0, 2 ** 32)), knobs, config,
                               villages[(index - 1) % len(villages)])
        scene_path = output / "scenes" / f"{map_id}.json"
        image_path = output / "images" / f"{map_id}.png"
        write_json(scene_path, scene)
        metadata = render_scene(scene, config, image_path)
        write_json(output / "metadata" / f"{map_id}.json", metadata)
        hashes[map_id] = image_hash(image_path)
        all_plots += len(scene.plots)
        visible_total += len(metadata.label_boxes)
        context = Context(scene, metadata, config)
        labels.extend(context.areas)
        areas.extend(context.areas.values())
        evidence[map_id] = (Verifier(read_json(scene_path), config.model_dump()),
                            label_checks(scene, metadata, config), symbol_failures(scene, metadata))
        for family, propose in FAMILIES.items():
            # Bound raw proposals per family and map, keeping hard cases in the denominator.
            options = []
            limit = None if family == "direction" and config.north_probe_minimum else max(24, len(scene.plots))
            for candidate in islice(propose(context), limit):
                if isinstance(candidate, Rejection):
                    rejections.append(candidate)
                else:
                    options.append(candidate)
            if family == "block_count":
                options.sort(key=lambda task: not set(task.plot_ids) <= set(metadata.label_boxes))
            if family == "direction" and config.north_probe_minimum:
                options.sort(key=lambda task: not (
                    task.is_north_probe and set(task.plot_ids) <= set(metadata.label_boxes)
                ))
            groups[family][map_id] = options

    candidates = oversample(groups, config)
    sampled_ids = {task.task_id for task in candidates}
    identity_fields = {"task_id", "family", "map_id"}
    never_sampled = [
        task.model_dump(include=identity_fields)
        for by_map in groups.values() for proposals in by_map.values()
        for task in proposals if task.task_id not in sampled_ids
    ]
    eligible = []
    qa_passes = verified = 0
    disagreement_cases = []
    seen: set[tuple[str, str, str]] = set()
    for candidate in candidates:
        verifier, qa, symbols = evidence[candidate.map_id]
        answer, naive = verifier.recompute(candidate.model_dump(mode="json"))
        verification = answer == candidate.answer and naive == candidate.naive_answer
        verified += int(verification)
        reasons = [qa[key] for key in candidate.plot_ids if qa[key]]
        if candidate.is_north_probe and qa[candidate.naive_answer]:
            reasons.append(qa[candidate.naive_answer])
        if symbols:
            reasons.insert(0, "qa_symbol_outside_host")
        qa_passes += int(not reasons)
        key = candidate.image_path, candidate.question, str(candidate.answer)
        if not verification:
            reason = "verifier_mismatch"
            disagreement_cases.append({
                "task_id": candidate.task_id, "map_id": candidate.map_id, "family": candidate.family,
                "plot_ids": candidate.plot_ids, "generator_answer": candidate.answer,
                "verifier_answer": answer, "generator_naive_answer": candidate.naive_answer,
                "verifier_naive_answer": naive,
            })
        elif reasons:
            reason = reasons[0]
        elif key in seen:
            reason = "duplicate_task"
        else:
            seen.add(key)
            candidate.checks = {"generator_ambiguity": True, "independent_verifier": True,
                                "label_presence": True, "render_qa": True, "unique": True}
            eligible.append(candidate)
            continue
        rejections.append(Rejection(candidate.task_id, candidate.family, candidate.map_id, reason))

    validation = output / "validation"
    rejection_path = validation / "rejections.jsonl"
    write_jsonl(rejection_path, (asdict(record) for record in rejections))
    mismatches = len(disagreement_cases)
    if mismatches > len(candidates) * config.max_verifier_disagreement:
        failed = [record.task_id for record in rejections if record.reason == "verifier_mismatch"]
        raise ValueError(f"Independent verifier disagreed on {mismatches}/{len(candidates)} candidates: {failed}")
    final = select_tasks(eligible, config)
    final_ids = {task.task_id for task in final}
    passed_not_sampled = [
        task.model_dump(include=identity_fields) for task in eligible if task.task_id not in final_ids
    ]
    rejected_ids = [record.task_id for record in rejections]
    ledger_ids = [*final_ids, *rejected_ids, *(row["task_id"] for row in passed_not_sampled),
                  *(row["task_id"] for row in never_sampled)]
    if len(set(ledger_ids)) != len(ledger_ids):
        raise ValueError("Duplicate candidate IDs in generation log")
    write_jsonl(validation / "passed_not_sampled.jsonl", passed_not_sampled)
    write_jsonl(validation / "never_sampled.jsonl", never_sampled)
    distances = [(a, b, hashes[a] - hashes[b]) for a, b in combinations(hashes, 2)]
    minimum = min((distance for _, _, distance in distances), default=None)
    if minimum is not None and minimum < config.hamming_min:
        raise ValueError(f"Perceptual duplicate maps: {[item for item in distances if item[2] < config.hamming_min]}")
    balance = summaries(final, labels, areas, config)
    assert_quality(balance, config)
    summary = {
        "seed": config.seed, "maps": config.n_maps, "candidates": len(ledger_ids),
        "oversampled": len(candidates), "accepted": len(final),
        "quality_rejections": {"total": len(rejections),
                               "by_reason": dict(Counter(record.reason for record in rejections))},
        "passed_not_sampled": len(passed_not_sampled), "never_sampled": len(never_sampled),
        "verifier_agreement": {"agreed": verified, "checked": len(candidates), "accepted_agreed": len(final),
                               "rate": verified / len(candidates), "disagreed": mismatches,
                               "disagreement_cases": disagreement_cases},
        "render_qa": {"passed": qa_passes, "checked": len(candidates), "rate": qa_passes / len(candidates),
                      "accepted_passed": len(final), "labelled_plots": visible_total, "plots": all_plots},
        "balance": balance, "dedupe": {"status": "pass", "minimum_hamming": minimum, "pairs": len(distances),
                                     "required_hamming": config.hamming_min, "duplicate_accepted_tasks": 0},
        "determinism": {"status": "pending"},
        "map_image_hashes": {key: str(value) for key, value in hashes.items()},
    }
    write_jsonl(output / "tasks.jsonl", final)
    write_json(validation / "validation_summary.json", summary)
    write_json(output / "run_info.json", {"utc": datetime.now(timezone.utc).isoformat(),
                                         "python": platform.python_version(), "platform": platform.platform()})
    previous.write_text(file_manifest(output), encoding="utf-8", newline="\n")
    return summary


def validate(output: Path, config: Config, repeat: bool = False, *, cross_platform: bool = False) -> dict:
    manifest_path = output / "manifest.sha256"
    manifest = manifest_path.read_text(encoding="utf-8")
    if manifest != file_manifest(output):
        raise ValueError(f"Manifest mismatch in {output}")
    summary_path = output / "validation" / "validation_summary.json"
    summary = read_json(summary_path)
    tasks = [Task.model_validate(row) for row in read_jsonl(output / "tasks.jsonl")]
    rejections = read_jsonl(output / "validation" / "rejections.jsonl")
    remaining = [*rejections]
    if "quality_rejections" in summary:
        passed = read_jsonl(output / "validation" / "passed_not_sampled.jsonl")
        unsampled = read_jsonl(output / "validation" / "never_sampled.jsonl")
        reasons = Counter(row["reason"] for row in rejections)
        quality = summary["quality_rejections"]
        if (len(rejections) != quality["total"] or reasons != quality["by_reason"]
                or len(passed) != summary["passed_not_sampled"] or len(unsampled) != summary["never_sampled"]):
            raise ValueError("Candidate outcome groups do not reconcile")
        remaining.extend(passed)
        remaining.extend(unsampled)
    if len(tasks) + len(remaining) != summary["candidates"] or len(tasks) != summary["accepted"]:
        raise ValueError("Candidate ledger does not reconcile")
    if len({task.task_id for task in tasks} | {record["task_id"] for record in remaining}) != summary["candidates"]:
        raise ValueError("Duplicate candidate IDs in validation ledger")
    if not all(task.checks and all(task.checks.values()) and set(task.plot_ids) <= set(task.visible_labels)
               for task in tasks):
        raise ValueError("Accepted task without its validation checks")
    if repeat or cross_platform:
        with TemporaryDirectory(prefix="nakshabench determinism ") as second:
            other = Path(second)
            regenerated = generate(config, other)
            if cross_platform:
                return {**summary, "cross_platform": compare_datasets(output, other)}
            new_manifest = (other / "manifest.sha256").read_text(encoding="utf-8")
            summary_file = "validation/validation_summary.json"
            def compute_entries(content: str) -> list[str]:
                return [line for line in content.splitlines() if not line.endswith(f"  {summary_file}")]
            summary_base = {**summary, "determinism": {"status": "pending"}}
            if compute_entries(manifest) != compute_entries(new_manifest) or summary_base != regenerated:
                raise ValueError("Repeat generation did not reproduce the dataset manifest")
            summary["determinism"] = {"status": "pass", "matching_files": len(new_manifest.splitlines()),
                                      "excluded": ["run_info.json", "manifest.sha256"]}
            write_json(summary_path, summary)
            write_json(other / summary_file, summary)
            verified_manifest = file_manifest(output)
            if verified_manifest != file_manifest(other):
                raise ValueError("Validated dataset manifests differ")
            manifest_path.write_text(verified_manifest, encoding="utf-8", newline="\n")
    return summary
