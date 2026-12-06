"""Refresh the submission documentation and curated evidence from a full run."""
from collections import Counter, defaultdict
from pathlib import Path
from shutil import copyfile

from nakshabench.io import read_json, read_jsonl, write_json
from nakshabench.qa.checks import summarize_candidate_outcomes

ROOT = Path(__file__).resolve().parents[1]


def _markdown_table(table: dict) -> str:
    def row(values: list[str]) -> str:
        return "| " + " | ".join(str(value).replace("|", r"\|") for value in values) + " |"

    columns = table["columns"]
    return "\n".join([row(columns), row(["---"] * len(columns)), *(row(values) for values in table["rows"])])


def refresh_readme(headline: dict) -> None:
    path = ROOT / "README.md"
    readme = path.read_text(encoding="utf-8")
    start, payload = readme.split("<!-- results:start -->", maxsplit=1)
    _, end = payload.split("<!-- results:end -->", maxsplit=1)
    note = "These rows come from the latest recorded benchmark report."
    path.write_text(start + "<!-- results:start -->\n" + _markdown_table(headline)
                    + "\n\n" + note + "\n<!-- results:end -->" + end, encoding="utf-8", newline="\n")


def refresh_answer_prior_docs(audit: dict) -> None:
    start, end = "<!-- answer-priors:start -->", "<!-- answer-priors:end -->"

    def replace(relative: str, paragraphs: list[str]) -> None:
        path = ROOT / relative
        existing = path.read_text(encoding="utf-8")
        before, block = existing.split(start, 1)
        _, after = block.split(end, 1)
        path.write_text(before + start + "\n" + "\n\n".join(paragraphs) + "\n" + end + after,
                        encoding="utf-8", newline="\n")

    tables = audit["tables"]
    family = _markdown_table(tables["family"])
    ranks = _markdown_table(tables["scale_ranks"])
    findings = audit["findings"]
    replace("README.md", [family, audit["majority_note"], audit["scale_chance_note"],
                           "See the [full answer distributions and scale ranks](docs/VALIDATION.md#answer-prior-audit)."])
    replace("docs/VALIDATION.md", [audit["majority_note"], family, audit["scale_chance_note"],
                                   _markdown_table(tables["distribution"]),
                                   *([findings["adjacency_count"]] if "adjacency_count" in findings else []), ranks,
                                   *([findings["scale_length"]] if "scale_length" in findings else []),
                                   audit["future_version"]])
    adjacency = audit["by_family"].get("adjacency_count", {})
    histogram = ", ".join(f'{entry["answer"]}={entry["count"]}' for entry in adjacency.get("distribution", []))
    replace("docs/TECHNICAL.md", [f"Accepted adjacency answer counts are {histogram}.", ranks,
                                  *([findings["scale_length"]] if "scale_length" in findings else []),
                                  audit["scale_chance_note"], audit["future_version"]])


def refresh_findings(metrics: dict) -> None:
    path = ROOT / "docs" / "TECHNICAL.md"
    existing = path.read_text(encoding="utf-8")
    before, inside = existing.split("<!-- findings:start -->", maxsplit=1)
    _, after = inside.split("<!-- findings:end -->", maxsplit=1)
    n = metrics["accepted"]
    maps = metrics["maps"]
    directions = metrics["direction_tasks"]
    probes = metrics["north_probe_count"]
    probe_maps = metrics["north_probe_maps"]
    statements = [
        f"The frozen set contains {n} tasks across {maps} maps. "
        f"{probes} of {directions} direction tasks have a visible, distinct page-up answer across {probe_maps} maps."
    ]
    measures = metrics["models"]
    priorities = {row[0]: position for position, row in enumerate(metrics["headline"]["rows"])}
    for key, metric in sorted(measures.items(), key=lambda item: priorities[item[1]["display_name"]]):
        score = metric["overall"]
        name = metric["display_name"]
        if not score["scored"]:
            statements.append(f"{name} has no scored responses.")
            continue
        north = metric["ignored_north"]
        gap = metric["devanagari_minus_latin"]
        statement = f'{name} scored {score["correct"]}/{score["scored"]} ({score["accuracy"]:.1%}).'
        if north["denominator"] and metric["mode"] != "majority":
            statement += f' It selected the page-up answer on {north["count"]}/{north["denominator"]} diagnostic questions.'
        interval = metric.get("devanagari_minus_latin_ci_95")
        if gap is not None and interval is not None:
            lo, hi = (value * 100 for value in interval)
            if lo <= 0 <= hi:
                statement += f" Its Devanagari minus Latin 95% CI was {lo:+.1f} to {hi:+.1f} percentage points."
            else:
                statement += (f" Its Devanagari minus Latin accuracy gap was {gap * 100:+.1f} percentage points "
                              f"(95% CI {lo:+.1f} to {hi:+.1f}).")
        comparisons = metrics["matched_comparisons"].get(key, {})
        for reference, paired in comparisons.items():
            if measures[reference]["mode"] in {"blind", "blind_guess"} and paired["accuracy_gap"] is not None:
                label = "best-guess" if measures[reference]["mode"] == "blind_guess" else "refusals-allowed"
                statement += (f' Its accuracy gap versus the {label} blind baseline was '
                              f'{paired["accuracy_gap"] * 100:+.1f} percentage points on {paired["paired_tasks"]} shared tasks.')
        statements.append(statement)
    progression = metrics.get("family_progression", {})
    measured_families = [family for family, values in progression.items() if values["strictly_improves"] is not None]
    if measured_families:
        improving = [family.replace("_", " ") for family in measured_families if progression[family]["strictly_improves"]]
        if improving:
            statements.append(f"Accuracy improved with separated intervals at each tier transition for {', '.join(improving)}.")
    tier_note = metrics.get("upper_tier_comparison", {}).get("note")
    if tier_note:
        statements.append(tier_note)
    statements.extend(metrics.get("script_gap_findings", {}).values())
    adjacency_finding = metrics.get("answer_prior_audit", {}).get("findings", {}).get("adjacency_count")
    if adjacency_finding:
        statements.append(adjacency_finding)
    for name, record in metrics.get("detailed_failures", {}).items():
        counts = ", ".join(f'{family.replace("_", " ")} ({count})' for family, count in record["by_family"].items() if count)
        if counts:
            statements.append(f'{name} had {record["total"]} scored failures across {counts}.')
    live = metrics["live_evaluation"]
    if live["status"] == "pending":
        statements.append("Live vision and blind estimates are pending. " + " ".join(live["issues"]))
    for name, record in live["models"].items():
        if record["status"] in {"partial", "unavailable"}:
            reasons = ", ".join(f"{reason} ({count})" for reason, count in record["failure_reasons"].items())
            statements.append(f'{name} returned usable responses for {record["scored"]}/{record["total"]} tasks. {reasons}.')
    human = metrics["human_audit"]
    if human["status"] == "complete":
        statements.append(f'The human audit scored {human["summary"]}.')
    else:
        statements.append("The human audit is pending.")
    text = before + "<!-- findings:start -->\n" + "\n\n".join(statements) + "\n<!-- findings:end -->" + after
    path.write_text(text, encoding="utf-8", newline="\n")


def refresh_validation(summary: dict) -> None:
    summary = summarize_candidate_outcomes(summary)
    quality = summary["quality_rejections"]
    agreement = summary["verifier_agreement"]
    render = summary["render_qa"]
    balance = summary["balance"]
    dedupe = summary["dedupe"]
    deterministic = summary["determinism"]
    text = f"""# Validation evidence

The master seed is {summary['seed']}. The frozen benchmark contains **{summary['accepted']} tasks across {summary['maps']} maps**.

| Check | Observed result |
| --- | --- |
| Proposal ledger | {summary['candidates']} total, {summary['accepted']} accepted. |
| Quality rejections | {quality['total']}. |
| Passed all checks but not sampled | {summary['passed_not_sampled']}. |
| Candidates never sampled | {summary['never_sampled']}. |
| Oversampled verifier and QA pool | {summary['oversampled']} proposals. |
| Independent verifier | {agreement['agreed']}/{agreement['checked']} in the checked pool and {agreement['accepted_agreed']}/{summary['accepted']} accepted. |
| Pixel QA | {render['passed']}/{render['checked']} in the checked pool and {render['accepted_passed']}/{summary['accepted']} accepted. |
| Rendered labels | {render['labelled_plots']}/{render['plots']} plots have labels. |
| Linux SHA-256 repeat comparison | {deterministic['status']}, {deterministic.get('matching_files', 0)} matching files. |
| Image deduplication | {dedupe['status']}, {dedupe['pairs']} pairs, minimum {dedupe['minimum_hamming']} Hamming bits. |
| Accepted duplicate tasks | {dedupe['duplicate_accepted_tasks']}. |
| Road-access yes rate | {balance['road_yes_rate']:.1%}, with equal yes/no counts in each six-map batch. |
| Area comparison first-listed rate | {balance['area_first_rate']:.1%}. |
| Scale choice counts | {', '.join(f'{letter}={count}' for letter, count in balance['scale_letters'].items())}. |
| Pearson correlation of label with area | {balance['plot_label_area_pearson_r']:.4f}. |
| Rotated direction questions | {balance['direction_rotated_rate']:.1%}, with {balance['direction_distinct_naive']} distinct page-up alternatives. |

Each accepted answer has two independent geometric computations. The second reads the saved JSON and uses shoelace moments, collinear segment overlap, and point-in-polygon tests with no GEOS, SciPy, or generator import. A disagreement on the answer or its eligibility rejects the proposal.

The render check uses supersampled label boxes, polygon margins, visible numeral height, non-empty pre-scan text, and symbol containment. Questions with unreadable plot numbers are rejected. Render metadata is saved for inspection.

The manifest covers rendered PNGs, scene JSON, render metadata, accepted tasks, and the validation ledger. The comparison covers deterministic artifacts and excludes the environment and timestamp file and the manifest itself. Byte stability was tested in repeat runs on the same Linux environment.

## Quality rejections by reason

| Reason | Count |
| --- | ---: |
"""
    text += "".join(f"| `{name}` | {count} |\n" for name, count in quality["by_reason"].items())
    text += ("\nQuality rejections include failures of the generator filters, independent verification, and render checks. "
             "Approved candidates excluded by the final stratified draw and candidates outside the verifier and QA pool each have a separate ledger. "
             "The [full validation record](../validation/validation_summary.json) includes coverage tables, integer histograms, and per-map perceptual hashes.\n")
    path = ROOT / "docs" / "VALIDATION.md"
    existing = path.read_text(encoding="utf-8") if path.is_file() else ""
    _, marker, evidence = existing.partition("## Fresh checkout")
    if marker:
        text += "\n" + marker + evidence
    path.write_text(text, encoding="utf-8", newline="\n")



def curate_samples() -> None:
    tasks = read_jsonl(ROOT / "data" / "tasks.jsonl")
    index = read_json(ROOT / "results" / "index.json")
    by_map: dict[str, list[dict]] = defaultdict(list)
    for task in tasks:
        by_map[task["map_id"]].append(task)
    all_results = {}
    for name, record in index["models"].items():
        all_results[name] = {row["task_id"]: row for row in read_jsonl(ROOT / "results" / record["file"])}
    remaining = set(by_map)
    used: Counter = Counter()
    chosen = []
    while len(chosen) < 10 and remaining:
        def score(map_id: str) -> tuple[float, str]:
            tasks_here = by_map[map_id]
            knobs = tasks_here[0]["knobs"]
            traits = list(knobs.items()) + [("family", family) for family in {task["family"] for task in tasks_here}]
            return sum(1 / (used[trait] + 1) for trait in traits), map_id

        map_id = max(remaining, key=score)
        remaining.remove(map_id)
        chosen.append(map_id)
        used.update(by_map[map_id][0]["knobs"].items())
        used.update(("family", task["family"]) for task in by_map[map_id])

    root = ROOT / "samples"
    model_names = ", ".join(all_results)
    rows = ["# NakshaBench sample index", "",
            f"Each sample includes a map and its accepted tasks with available responses and correctness for {model_names}.", "",
            "| Map | Plots / labels | Rotation | Scan | Script | Tasks and answers |",
            "| --- | --- | --- | ---: | --- | --- |"]
    for map_id in sorted(chosen):
        tasks_here = by_map[map_id]
        first = tasks_here[0]
        scene = read_json(ROOT / "data" / first["scene_path"])
        directory = root / map_id
        directory.mkdir(parents=True, exist_ok=True)
        copyfile(ROOT / "data" / first["image_path"], directory / "map.png")
        records = [{"task": task, "model_responses": {name: responses[task["task_id"]]
                                                      for name, responses in all_results.items()
                                                      if task["task_id"] in responses}}
                   for task in tasks_here]
        write_json(directory / "tasks.json", {"map_id": map_id, "scene_name": scene["name"], "records": records})
        knobs = first["knobs"]
        rows.append(f"| [{scene['name']}]({map_id}/map.png) | {knobs['plot_count_tier']} / {knobs['label_px_tier']} | "
                    f"{knobs['rotation']} | {knobs['degradation']} | {knobs['script']} | "
                    f"[{len(tasks_here)} tasks]({map_id}/tasks.json) |")
    rows += ["", "Six renderer smoke outputs also appear in [preview/](preview/).", ""]
    (root / "README.md").write_text("\n".join(rows), encoding="utf-8", newline="\n")


def main() -> None:
    metrics = read_json(ROOT / "reports" / "metrics.json")
    refresh_readme(metrics["headline"])
    refresh_findings(metrics)
    refresh_validation(read_json(ROOT / "validation" / "validation_summary.json"))
    refresh_answer_prior_docs(metrics["answer_prior_audit"])
    curate_samples()


if __name__ == "__main__":
    main()
