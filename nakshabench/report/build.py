"""Build a portable HTML report and Markdown summary from recorded results."""
from base64 import b64encode
from collections import Counter, defaultdict, deque
from hashlib import sha256
from html import escape
from io import BytesIO
import json
from pathlib import Path

from PIL import Image

from nakshabench.config import Config
from nakshabench.evaluate.baselines import guessing_chance, majority_predictions
from nakshabench.evaluate.runner import dataset_file
from nakshabench.io import read_json, read_jsonl, write_json
from nakshabench.qa.checks import summarize_candidate_outcomes
from nakshabench.report.charts import FAMILY_NAMES, family_chart, heatmap, knob_chart, plot_style
from nakshabench.report.metrics import (failure_breakdown, intervals_separate, matched_gap, measure_model,
                                       shared_vision_failures, tally, wilson)
from nakshabench.report.priors import answer_prior_audit, prior_findings
from nakshabench.schemas import Result, Task
from nakshabench.tasks.sampler import levels

HEADERS = ("Model or baseline", "Accuracy (95% Wilson CI)", "Best family", "Worst family", "Ignored north",
           "Devanagari minus Latin (95% CI)")
REPRODUCE = r'''py -3.12 -m venv ".venv312"
if ($LASTEXITCODE -ne 0) { throw "Python 3.12 is required." }
& ".\.venv312\Scripts\python.exe" -m pip install --only-binary=:all: -r "requirements.txt"
if ($LASTEXITCODE -ne 0) { throw "Wheel installation failed." }
& ".\.venv312\Scripts\python.exe" -m pip install --no-deps -e "."
if ($LASTEXITCODE -ne 0) { throw "Package installation failed." }
& ".\.venv312\Scripts\nakshabench.exe" all --models mock
& ".\.venv312\Scripts\python.exe" -m pytest -q'''

STYLE = """
:root{background:#f3eedf;color:#25382c;font-family:system-ui,sans-serif;scroll-behavior:smooth}
*{box-sizing:border-box}
body{margin:0}
header{background:#234c3e;color:#f8f2df;border-bottom:6px solid #b67453}
header div,main,footer{max-width:1220px;margin:auto;padding:clamp(20px,4.6vw,58px)}
header div{padding-bottom:36px}
h1,h2,h3{font-family:Georgia,serif;font-weight:normal}
h1{font-size:clamp(3.3rem,9vw,7rem);line-height:.9;letter-spacing:-.055em;margin:0 0 14px}
h2{font-size:clamp(1.6rem,4vw,2.5rem);margin:0 0 16px}
h3{font-size:1.35rem;margin:0 0 10px}
p{max-width:84ch;line-height:1.55}
header p{font-size:1.1rem;color:#f2e6d1}
nav{display:flex;gap:20px;flex-wrap:wrap;margin-top:24px}
nav a{color:#f8f2df;text-underline-offset:.25em}
section{margin:0 0 58px;scroll-margin-top:20px}
.table-wrap{overflow:auto;background:#fbf7eb;border:1px solid #d8cfba}
table{width:100%;border-collapse:collapse;font-size:.92rem;text-align:left}
th,td{padding:.78rem .85rem;border-bottom:1px solid #e2d9c6;vertical-align:top}
thead{background:#e6e9d9}
tr:last-child td{border-bottom:0}
figcaption{font-size:.9rem;margin:9px 0;color:#485448}
figure{margin:0 0 18px;background:#fbf7eb;border:1px solid #d8cfba;padding:12px}
figure img{display:block;width:100%;height:auto}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(280px,100%),1fr));gap:16px}
article{background:#fbf7eb;border:1px solid #d8cfba;padding:16px}
article img{display:block;width:100%;height:auto;border:1px solid #d8cfba}
article p{font-size:.94rem}
.tag{color:#94492f;font-weight:600}
pre{overflow:auto;padding:1rem;background:#e8e7d8;font-size:.84rem;line-height:1.6}
details{margin-top:18px}
summary{cursor:pointer;font-weight:600}
footer{border-top:1px solid #d8cfba;font-size:.9rem}
"""


def _accuracy(correct: int, count: int) -> str:
    low, high = wilson(correct, count)
    return f"{correct / count:.1%} ({low:.1%} to {high:.1%})"


def _script_gap(metric: dict) -> str:
    interval = metric["devanagari_minus_latin_ci_95"]
    if interval is None:
        return "n/a"
    low, high = (value * 100 for value in interval)
    return f'{metric["devanagari_minus_latin"] * 100:+.1f} pp ({low:+.1f} to {high:+.1f} pp)'


def _rate_with_count(events: int, total: int) -> str:
    return f"{events}/{total} ({events / total:.1%})" if total else "n/a"


def _chance_cell(family: str, rate: float | None) -> str:
    if rate is None:
        return "n/a"
    return f"{rate:.1%} (middle-rank pick)" if family == "scale_length" else f"{rate:.1%}"


def _model_answer(response: dict | None) -> str:
    if response is None:
        return "No response"
    if response["error"]:
        return f'Request error ({response["error"]})'
    if response["answer"] is None:
        return f'Unparsed ({response["raw_response"].strip() or "empty response"})'
    return f'{response["answer"]} ({"correct" if response["correct"] else "incorrect"})'


def _table(headers: tuple[str, ...], rows: list[tuple]) -> str:
    header = "".join(f"<th scope='col'>{escape(column)}</th>" for column in headers)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(value))}</td>" for value in row) + "</tr>" for row in rows)
    return f"<div class='table-wrap'><table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>"


def _md_table(headers: tuple[str, ...], rows: list[tuple]) -> str:
    def line(values: tuple) -> str:
        return "| " + " | ".join(str(value).replace("|", r"\|").replace("\n", " ") for value in values) + " |\n"
    return line(headers) + line(tuple("---" for _ in headers)) + "".join(line(row) for row in rows)


def _rate(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.1%}"


def mutation_section(validation_dir: Path) -> tuple[str, str, dict]:
    """Render the committed mutation report. Missing evidence stays pending."""
    path = validation_dir / "mutation_report.json"
    if not path.is_file():
        pending = {"status": "pending"}
        html = '<section id="mutation"><h2>Mutation testing</h2><p>Mutation report: pending.</p></section>'
        return html, "\n## Mutation testing\n\nMutation report: pending.\n", pending
    report = read_json(path)
    headers = ("Part", "Type", "Mutants", "Detected", "Survived", "Equivalent excluded", "Detection rate")
    rows = []
    for part, section in report["parts"].items():
        rows.append((part, "overall", section["overall"]["mutants"], section["overall"]["detected"],
                     section["overall"]["survived"], section["overall"]["equivalent_excluded"],
                     _rate(section["overall"]["detection_rate"])))
        for name, row in section["by_type"].items():
            rows.append((part, name, row["mutants"], row["detected"], row["survived"],
                         row["equivalent_excluded"], _rate(row["detection_rate"])))
    notes = []
    for part, section in report["parts"].items():
        for mutant in section["mutants"]:
            if mutant["outcome"] == "equivalent":
                notes.append(f'{part} {mutant["id"]}: {mutant["explanation"]}')
    note = (" Every equivalent mutant is excluded from the detection rate."
            if any(section["overall"]["equivalent_excluded"] for section in report["parts"].values())
            else " No controlled corruption was equivalent.")
    html = ("<section id=\"mutation\"><h2>Mutation testing</h2>"
            + _table(headers, rows)
            + f"<p>{escape(note.strip())}</p>"
            + "".join(f"<p>{escape(item)}</p>" for item in notes)
            + "</section>")
    markdown = "\n## Mutation testing\n\n" + _md_table(headers, rows) + "\n" + note.strip() + "\n"
    if notes:
        markdown += "\n".join(notes) + "\n"
    return html, markdown, {"status": report["status"], "parts": {
        name: section["overall"] for name, section in report["parts"].items()}}


def _family_extremes(by_family: dict) -> tuple[str, str]:
    scores = {family: entry["accuracy"] for family, entry in by_family.items() if entry["scored"]}
    if not scores:
        return "", ""
    minimum, maximum = min(scores.values()), max(scores.values())
    if minimum == maximum:
        return f"All tied ({maximum:.1%})", f"All tied ({minimum:.1%})"

    def format_score(value: float) -> str:
        names = ", ".join(family for family, score in sorted(scores.items()) if score == value)
        return f"{names} ({value:.1%})"

    return format_score(maximum), format_score(minimum)


def _thumbnail(path: Path) -> str:
    stream = BytesIO()
    with Image.open(path) as file:
        image = file.convert("RGB")
    image.thumbnail((530, 530), Image.Resampling.LANCZOS)
    image.save(stream, format="JPEG", quality=87)
    return "data:image/jpeg;base64," + b64encode(stream.getvalue()).decode("ascii")


def _failure_examples(tasks: dict[str, Task], series: dict[str, dict[str, Result]]) -> list[dict]:
    groups: dict[str, dict[str, deque[tuple[Task, Result]]]] = defaultdict(lambda: defaultdict(deque))
    for name, results in series.items():
        for task_id, result in results.items():
            if not result.correct and not result.error:
                task = tasks[task_id]
                groups[task.family][name].append((task, result))
    chosen = []
    used: set[str] = set()
    model_counts: Counter[str] = Counter()
    for _ in range(12):
        for group in groups.values():
            for name in sorted(group, key=model_counts.__getitem__):
                candidates = group[name]
                while candidates and candidates[0][0].task_id in used:
                    candidates.popleft()
                if not candidates:
                    continue
                task, result = candidates.popleft()
                answer = result.parsed_answer
                if answer is None:
                    answer = result.raw_response.strip()[:300] or "(empty response)"
                chosen.append({"model": name, "task_id": task.task_id, "family": task.family,
                               "image_path": task.image_path, "question": task.question, "expected": task.answer,
                               "answer": answer, "category": result.error_type or "unknown"})
                used.add(task.task_id)
                model_counts[name] += 1
                if len(chosen) == 12:
                    return chosen
                break
    return chosen


def _gallery(examples: list[dict], root: Path) -> str:
    cards = []
    for example in examples:
        image = _thumbnail(dataset_file(root, example["image_path"]))
        cards.append(f"""<article>
<img src="{image}" loading="lazy" alt="Map for {escape(example['family'])}">
<p class="tag">{escape(example['model'])} · {escape(example['category'])}</p>
<p>{escape(example['task_id'])}</p>
<p>{escape(example['question'])}</p>
<p><b>Correct</b> {escape(str(example['expected']))}<br><b>Model answer</b> {escape(str(example['answer']))}</p>
</article>""")
    return f"<div class='grid'>{''.join(cards)}</div>" if cards else ""


def build_report(tasks_path: Path, results_dir: Path, validation_dir: Path, output: Path, config: Config) -> str:
    task_list = [Task.model_validate(row) for row in read_jsonl(tasks_path)]
    tasks = {task.task_id: task for task in task_list}
    fingerprint = sha256(tasks_path.read_bytes()).hexdigest()
    index_path = results_dir / "index.json"
    index = read_json(index_path) if index_path.is_file() else {}
    if index and index["tasks_sha256"] != fingerprint:
        raise ValueError("Evaluation results describe a different dataset")
    entries = index.get("models", {})
    model_order = [model for ids in config.models.values() for model in ids]
    ordered_names = dict.fromkeys([*model_order, f"blind_guess:{config.blind_model}", f"blind:{config.blind_model}", *entries])
    entries = {name: entries[name] for name in ordered_names if name in entries}
    series = {name: {result.task_id: result for result in (
                  Result.model_validate(row) for row in read_jsonl(dataset_file(results_dir, entry["file"])))}
              for name, entry in entries.items()}
    for name, results in series.items():
        entry = entries[name]
        if set(results) - tasks.keys() or (entry["mode"] != "blind_guess" and results.keys() != tasks.keys()):
            raise ValueError("Evaluation results are incomplete or contain unknown task IDs")
        if entry["mode"] == "blind_guess" and (entry["dataset_total"] != len(tasks) or entry["total"] != len(results)):
            raise ValueError("Best-guess results do not match their recorded coverage")
    baseline_path = results_dir / "baselines.json"
    baseline = read_json(baseline_path) if baseline_path.is_file() else {}
    if baseline and baseline["tasks_sha256"] != fingerprint:
        raise ValueError("Baselines describe a different dataset")
    validation = summarize_candidate_outcomes(read_json(tasks_path.parent / "validation" / "validation_summary.json"))
    comparison_path = validation_dir / "cross_platform.json"
    cross_platform = read_json(comparison_path) if comparison_path.is_file() else {}
    if cross_platform.get("tasks_sha256") != fingerprint:
        cross_platform = {}
    human_path = validation_dir / "human_audit.json"
    human = read_json(human_path) if human_path.is_file() else {}
    if human.get("tasks_sha256") != fingerprint:
        human = {}
    if human.get("status") == "partial":
        human_status = f'Pending ({human["answered"]}/{human["total"]} answered)'
    else:
        human_status = _accuracy(human["correct"], human["total"]) if human.get("status") == "complete" else "Pending"

    direction_count = sum(task.family == "direction" for task in task_list)
    probe_count = sum(task.is_north_probe for task in task_list)
    probe_maps = len({task.map_id for task in task_list if task.is_north_probe})
    knob_levels = levels(config)
    rows: list[tuple] = []
    errors = ("parse_failure", "neighbour_confusion", "off_by_one", "ignored_north",
              "wrong_script_read", "other", "provider_error")
    error_rows = []
    live_path = results_dir / "live_status.json"
    live_status = read_json(live_path) if live_path.is_file() else {}
    if live_status.get("tasks_sha256") != fingerprint:
        live_status = {"status": "pending", "issues": [], "models": {}}
    live = {name: results for name, results in series.items()
            if entries[name]["provider"] != "offline" and entries[name]["mode"] == "vision"}

    chance = baseline.get("chance", {})
    predictions = majority_predictions(task_list)
    if predictions:
        series["majority"] = {
            key: Result(task_id=key, model_id="majority", provider="offline", prompt_version=config.prompt_version,
                        raw_response="", parsed_answer=answer, correct=tasks[key].answer == answer, error_type=None,
                        latency_ms=0.) for key, answer in predictions.items()
        }
    display = {"oracle": "Oracle (offline key check)", "random": "Random (offline draw)",
               "majority": "Family majority (in-sample)"}
    for name, entry in entries.items():
        if entry["mode"] in {"blind", "blind_guess"}:
            label = "best guess" if entry["mode"] == "blind_guess" else "refusals allowed"
            display[name] = f'Blind ({label}) - {name.split(":", 1)[-1]}'
    model_metrics = {}
    request_issues = []
    for name, results in series.items():
        entry = entries.get(name, {"provider": "offline", "mode": "majority"})
        visible_name = display.get(name, name)
        model_stats = measure_model(tasks, results, knob_levels)
        model_stats.update({"display_name": visible_name, "provider": entry["provider"], "mode": entry["mode"]})
        model_metrics[name] = model_stats
        overall = model_stats["overall"]
        accuracy = _accuracy(overall["correct"], overall["scored"]) if overall["scored"] else "Unavailable"
        if name == "majority" and overall["scored"] < len(tasks):
            accuracy += f' [{overall["scored"]}/{len(tasks)} applicable]'
        elif overall["scored"] < len(tasks):
            accuracy += f' [{overall["scored"]}/{len(tasks)} scored]'
        best, worst = _family_extremes(model_stats["by_family"])
        north = model_stats["ignored_north"]
        north_cell = f'{north["count"]}/{north["denominator"]} ({north["rate"]:.1%})' if north["denominator"] else "n/a"
        if north["denominator"] < north["eligible"]:
            north_cell += f' [{north["denominator"]}/{north["eligible"]} scored]'
        rows.append((visible_name, accuracy, best, worst, north_cell, _script_gap(model_stats)))
        counts = Counter(result.error_type for result in results.values() if result.error_type)
        if name != "majority":
            error_rows.append((visible_name, *(counts[key] for key in errors)))
        if model_stats["provider_errors"]:
            reasons = Counter(result.error for result in results.values() if result.error)
            request_issues.extend((visible_name, reason, count) for reason, count in sorted(reasons.items()))
    for name, record in live_status["models"].items():
        if name not in model_metrics:
            rows.append((name, record["status"].replace("_", " ").capitalize(), "", "", "", ""))
            request_issues.append((name, record["status"], ""))
    if chance:
        rows.append(("Effective analytical chance", f'{chance["rate"]:.1%} expected', "", "", "", ""))
    if not any(entry["mode"] == "blind" for entry in [*entries.values(), *live_status["models"].values()]):
        rows.append(("Blind (question only)", "Pending", "", "", "", ""))
    rows.append(("Human audit", human_status, "", "", "", ""))

    comparisons = {}
    gap_rows = []
    blind_names = [name for name, entry in entries.items() if entry["mode"] in {"blind", "blind_guess"}]
    for name, results in live.items():
        partners = [candidate for candidate in (*blind_names, "random", "majority") if candidate in series]
        comparisons[name] = {candidate: matched_gap(results, series[candidate]) for candidate in partners}
        for candidate, paired in comparisons[name].items():
            gap = paired["accuracy_gap"]
            if gap is not None:
                vision, reference = paired["vision"], paired["reference"]
                gap_rows.append((name, display.get(candidate, candidate), paired["paired_tasks"],
                                 _accuracy(vision["correct"], vision["scored"]),
                                 _accuracy(reference["correct"], reference["scored"]), f"{gap * 100:+.1f} pp"))

    def cell(score: dict) -> str:
        if not score["scored"]:
            return "n/a"
        return f'{score["correct"]}/{score["scored"]} ({score["accuracy"]:.1%})'

    measured = [(name, metric) for name, metric in model_metrics.items() if metric["overall"]["scored"]]
    model_names = tuple(metric["display_name"] for _, metric in measured)
    guess_key = f"blind_guess:{config.blind_model}"
    priors = answer_prior_audit(task_list, config, series.get(guess_key, {}))
    priors["findings"] = prior_findings(priors)
    priors["majority_note"] = ("The majority baseline chooses the first-listed plot for area comparison and uses the in-sample "
                               "mode for families with non-plot-ID answers. * Not applicable for symbol label and direction "
                               "because plot IDs are local to each map.")
    priors["future_version"] = ("For a future version, rebalance adjacency answers during stratified sampling and draw "
                                "distractor factors so the correct numerical rank is uniform across the four options.")
    family_priors = priors["by_family"]
    family_chance = {family: audit["analytical_chance"] for family, audit in family_priors.items()}
    family_models = [name for name, _ in measured if name != "majority"]
    if guess_key in family_models:
        family_models.remove(guess_key)
        family_models.insert(0, guess_key)
    def majority_cell(family: str) -> str:
        score = family_priors[family]["majority"]
        return cell(score) if score is not None else "Not applicable*"

    family_rows = [(family, _chance_cell(family, family_chance[family]), majority_cell(family),
                    *(cell(model_metrics[name]["by_family"][family]) for name in family_models))
                   for family in FAMILY_NAMES if family in family_priors]
    prior_table = [(family, _chance_cell(family, family_chance[family]), majority_cell(family),
                    cell(family_priors[family]["blind"])) for family, *_ in family_rows]
    distribution_rows = []
    for family, *_ in family_rows:
        audit = family_priors[family]
        counts = ", ".join(f'{entry["answer"]}={entry["count"]}' for entry in audit["distribution"])
        majority = audit["majority"]
        majority_rule = ("Not applicable*" if majority is None else
                         "First-listed plot" if family == "area_compare" else majority["answer"])
        distribution_rows.append((family, audit["total"], counts, majority_rule))
    scale = priors["scale_length"]
    scale_chance_note = ""
    if scale["total"] and scale["middle_count"] == scale["total"]:
        scale_chance_note = ("The correct scale length always occupies one of the two middle numerical ranks. Choosing "
                             "uniformly between them gives a 50% effective guessing floor for scale length.")
    priors["scale_chance_note"] = scale_chance_note
    rank_rows = [(label, _rate_with_count(count, scale["total"])) for label, count in zip(
        ("1st (smallest)", "2nd", "3rd", "4th (largest)"), scale["counts_by_rank"].values())] if scale["total"] else []
    priors["tables"] = {
        "family": {"columns": ("Family", "Analytical chance", "Majority (in-sample)", "Best-guess blind"),
                   "rows": prior_table},
        "distribution": {"columns": ("Family", "Tasks", "Answer counts", "Majority prediction"), "rows": distribution_rows},
        "scale_ranks": {"columns": ("Correct value's numerical rank", "Tasks"), "rows": rank_rows},
    }
    parse_rows = [(family, *(f'{metric["by_family"][family]["parse_failure_rate"]:.1%}'
                            if metric["by_family"][family]["scored"] else "n/a" for _, metric in measured))
                  for family, *_ in family_rows]
    guess_families = {}
    guess_rows = []
    guess_note = ""
    if guess_key in series:
        guess_results = series[guess_key]
        overall = model_metrics[guess_key]["overall"]
        cap = entries[guess_key]["call_budget"]
        parse_rate = _rate_with_count(overall["parse_failures"], overall["scored"])
        guess_note = (f'The best-guess baseline scored {overall["scored"]} of {len(tasks)} tasks with a {cap}-call budget. '
                      f'Overall parse failures were {parse_rate}. Each chance estimate uses the scored blind questions '
                      'in that family. Applicable majority predictions and vision responses use the shared scored tasks.')
        for family, *_ in family_rows:
            keys = [key for key, result in guess_results.items() if tasks[key].family == family and result.error is None]
            guess = tally(guess_results[key] for key in keys)
            chance_rate = sum(guessing_chance(tasks[key], config) for key in keys) / len(keys) if keys else None
            majority = family_priors[family]["majority"]
            matched_majority = None
            if majority is not None:
                matched_majority = tally(series["majority"][key] for key in keys)
            vision = {name: tally(results[key] for key in keys) for name, results in live.items()}
            guess_families[family] = {"blind": guess, "analytical_chance": chance_rate, "vision": vision,
                                      "majority": matched_majority}
            guess_rows.append((family, f'{guess["correct"]}/{guess["scored"]}' if keys else "n/a",
                               _accuracy(guess["correct"], guess["scored"]) if keys else "n/a",
                               _chance_cell(family, chance_rate),
                               cell(matched_majority) if matched_majority is not None else "Not applicable*",
                               _rate_with_count(guess["parse_failures"], guess["scored"]),
                               *(cell(score) for score in vision.values())))
    family_progression = {}
    progression_rows = []
    if live and len(model_order) > 1:
        for family, *_ in family_rows:
            shared = [task.task_id for task in task_list if task.family == family and all(
                name in live and live[name][task.task_id].error is None for name in model_order)]
            scores = [tally(live[name][key] for key in shared) for name in model_order] if shared else []
            accuracy = [score["accuracy"] for score in scores]
            separated = [intervals_separate(before["wilson_95"], after["wilson_95"])
                         for before, after in zip(scores, scores[1:])]
            improving = all(after > before for before, after in zip(accuracy, accuracy[1:])) if separated and all(separated) else None
            family_progression[family] = {"paired_tasks": len(shared), "accuracy": dict(zip(model_order, accuracy)),
                                          "adjacent_intervals_separate": separated, "strictly_improves": improving}
            verdict = "Overlapping CIs" if shared and improving is None else {True: "Yes", False: "No", None: "Unavailable"}[improving]
            progression_rows.append((family, len(shared), *(f"{value:.1%}" for value in accuracy),
                                     *(["n/a"] * (len(model_order) - len(accuracy))), verdict))
    knob_rows = [(knob, str(level), *(cell(metric["by_knob"][knob][str(level)]) for _, metric in measured))
                 for knob, values in knob_levels.items() for level in values]
    script_rows = []
    for _, metric in measured:
        scripts = metric["by_knob"]["script"]
        if "devanagari" in scripts and "latin" in scripts:
            script_rows.append((metric["display_name"], cell(scripts["devanagari"]), cell(scripts["latin"]),
                                _script_gap(metric)))

    upper_tiers = [name for name in model_order[-2:] if name in live] if len(model_order) >= 2 else []
    detailed_failures = {name: failure_breakdown(tasks, live[name], knob_levels) for name in upper_tiers}
    failure_totals = [("All scored failures", *(record["total"] for record in detailed_failures.values()))]
    failure_families = [(family, *(record["by_family"][family] for record in detailed_failures.values()))
                        for family, *_ in family_rows]
    failure_knobs = []
    for knob, values in knob_levels.items():
        for level in values:
            rates = (record["by_knob"][knob][str(level)] for record in detailed_failures.values())
            failure_knobs.append((knob, str(level), *(_rate_with_count(rate["failures"], rate["tasks"]) for rate in rates)))
    failure_cases = [(name, case["task_id"], case["family"], case["expected"],
                      case["answer"] if case["answer"] is not None else "Unparsed", case["category"],
                      *(case["knobs"][knob] for knob in knob_levels))
                     for name, record in detailed_failures.items() for case in record["cases"]]
    tier_comparison = {}
    tier_note = ""
    script_findings = {}
    for name, record in detailed_failures.items():
        interval = model_metrics[name]["devanagari_minus_latin_ci_95"]
        if interval is None:
            continue
        low, high = interval
        if low <= 0 <= high:
            script_findings[name] = (f"The 95% Devanagari minus Latin interval for {name} includes zero. "
                                     "The direction of its script gap is uncertain.")
        else:
            devanagari_errors = record["by_knob"]["script"]["devanagari"]["failures"]
            script_findings[name] = (f"The 95% Devanagari minus Latin interval for {name} excludes zero. "
                                     f'Devanagari maps accounted for {devanagari_errors} of its {record["total"]} scored errors.')
    if len(upper_tiers) == 2:
        left, right = (model_metrics[name] for name in upper_tiers)
        overall_separate = intervals_separate(left["overall"]["wilson_95"], right["overall"]["wilson_95"])
        script_separate = intervals_separate(left["devanagari_minus_latin_ci_95"], right["devanagari_minus_latin_ci_95"])
        tier_comparison = {"models": upper_tiers, "accuracy_intervals_separate": overall_separate,
                           "script_gap_intervals_separate": script_separate}
        messages = []
        for measure, separate in (("Overall accuracy", overall_separate), ("The Devanagari gap", script_separate)):
            if separate is not None:
                verb = "separate" if separate else "overlap"
                messages.append(f"{measure} intervals for {upper_tiers[0]} and {upper_tiers[1]} {verb}.")
        tier_note = " ".join(messages)
        tier_comparison["note"] = tier_note

    dataset_note = (f'{validation["accepted"]} accepted tasks across {validation["maps"]} maps. '
                    f'{validation["verifier_agreement"]["accepted_agreed"]}/{validation["accepted"]} accepted answers '
                    "verified independently.")
    live_scored = any(model_metrics[name]["overall"]["scored"] for name in live)
    if live_scored:
        live_note = "Live vision scores are available. Matched comparisons use tasks scored in both runs."
    elif live:
        live_note = "The live vision runs produced no scored responses. Request outcomes appear below."
    else:
        live_note = ("Live vision accuracy is pending. The offline oracle reads the checked key, "
                     "and random draws uniformly from the defined answer support.")
    if live_status["issues"] and (not live_scored or live_status["models"]):
        live_note += " " + " ".join(live_status["issues"])
    north_note = (f'{probe_count} of {direction_count} direction tasks have a visible, distinct page-up answer across '
                  f'{probe_maps} maps. Each rate uses the scored questions in this diagnostic subset. '
                  'Reference runs can match the page-up answer by chance.')
    chance_note = (f'Effective analytical chance predicts {chance["expected_correct"]:.2f} correct answers. '
                   f'The saved uniform draw produced {chance["random_observed"]} correct answers against its own '
                   f'{chance.get("uniform_expected_correct", chance["expected_correct"]):.2f} expected.') if chance else ""
    validation_rows = [
        ("Proposals", validation["candidates"]), ("Oversampled for verifier and render QA", validation["oversampled"]),
        ("Accepted", validation["accepted"]), ("Quality rejections", validation["quality_rejections"]["total"]),
        ("Passed all checks but not sampled", validation["passed_not_sampled"]),
        ("Candidates never sampled", validation["never_sampled"]),
        ("Verifier agreement on oversample", f'{validation["verifier_agreement"]["agreed"]}/{validation["oversampled"]}'),
        ("Render QA passes on oversample", f'{validation["render_qa"]["passed"]}/{validation["oversampled"]}'),
        ("SHA-256 repeat check", validation["determinism"]["status"]),
        ("Perceptual deduplication", validation["dedupe"]["status"]),
        ("Minimum image hash distance", validation["dedupe"]["minimum_hamming"]),
        ("Road access yes rate", f'{validation["balance"]["road_yes_rate"]:.1%}'),
        ("Area comparison first-option rate", f'{validation["balance"]["area_first_rate"]:.1%}'),
        ("Scale choice answers", ", ".join(f"{key} {count}" for key, count in validation["balance"]["scale_letters"].items())),
        ("Plot label vs. area Pearson r", f'{validation["balance"]["plot_label_area_pearson_r"]:.4f}'),
        ("Direction tasks on rotated maps", f'{validation["balance"]["direction_rotated_rate"]:.1%}'),
    ]
    if cross_platform.get("status") == "pass":
        validation_rows.extend([
            ("Linux repeat generation", "Byte-identical (SHA-256)"),
            ("Windows cross-platform comparison", f'Identical answers and decoded pixels across {cross_platform["tasks"]} '
             f'tasks and {cross_platform["decoded_images"]} maps. Metadata matched at {cross_platform["metadata_decimals"]} decimals.'),
        ])
    rejected = list(validation["quality_rejections"]["by_reason"].items())
    coverage_rows = [
        (family, knob, ", ".join(f"{level} = {count}" for level, count in counts.items()))
        for family, knobs in validation["balance"]["family_by_knob"].items() for knob, counts in knobs.items()
    ]
    integers = [(family, ", ".join(f"{answer} = {count}" for answer, count in hist.items()))
                for family, hist in validation["balance"]["integer_histograms"].items()]
    batches = [(batch, counts.get("yes", 0), counts.get("no", 0))
               for batch, counts in validation["balance"]["road_access_by_batch"].items()]

    figures = ""
    plot_series = {name: {key: result for key, result in series[name].items() if result.error is None}
                   for name, _ in measured}
    if plot_series:
        plot_style()
        chance_src = family_chart(task_list, plot_series, family_chance)
        knob_src = knob_chart(task_list, plot_series, knob_levels)
        figures = (f'<figure><img src="{chance_src}" alt="Accuracy by task family and analytical chance"></figure>'
                   f'<figure><img src="{knob_src}" alt="Accuracy across the five difficulty knobs"></figure>')
        heatmaps = [heatmap(task_list, records, name, list(config.plot_counts)) for name, records in plot_series.items()]
        figures += "<div class='grid'>" + "".join(
            f'<figure><img src="{src}" alt="Family by plot count heatmap for {escape(name)}"></figure>'
            for name, src in zip(plot_series, heatmaps)) + "</div>"
    examples = _failure_examples(tasks, live)
    shared_cases = shared_vision_failures(tasks, live)
    shared_headers = ("Task", "Image path (dataset-relative)", "Question", "Correct answer", *live)
    shared_rows = [(case["task_id"], case["image_path"], case["question"], case["correct_answer"],
                    *(_model_answer(case["model_answers"].get(name)) for name in live)) for case in shared_cases]
    block_misses = {name: [key for key, result in responses.items()
                           if tasks[key].family == "block_count" and result.error is None and not result.correct]
                    for name, responses in live.items()}
    block_rows = [(name, cell(model_metrics[name]["by_family"]["block_count"]), ", ".join(keys) or "None")
                  for name, keys in block_misses.items() if "block_count" in model_metrics[name]["by_family"]]
    block_shared = any(case["family"] == "block_count" for case in shared_cases)
    shared_note = (f"{len(shared_cases)} tasks have incorrect scored answers from at least two vision models. "
                   "The table lists every vision model's answer on those tasks.")
    block_note = ("Each block-count miss was made by a single vision model."
                  if any(block_misses.values()) and not block_shared else "")
    gallery = _gallery(examples, tasks_path.parent)
    gallery_count = len(examples)
    if gallery_count:
        gallery_note = f"{gallery_count} examples from recorded live vision responses."
    elif live_scored:
        gallery_note = "The recorded live image-model responses contain zero scored failures."
    elif live:
        gallery_note = "No failure examples are available because the live vision runs produced no scored responses."
    else:
        gallery_note = "Live model failure examples are pending."
    gap_headers = ("Vision model", "Reference", "Paired tasks", "Vision (95% Wilson CI)",
                   "Reference (95% Wilson CI)", "Accuracy gap")
    script_headers = ("Model or baseline", "Devanagari", "Latin", "Devanagari minus Latin (95% CI)")
    failure_headers = ("Model or baseline", "Request status", "Count")
    family_headers = ("Family", "Analytical chance", "Majority (in-sample)",
                      *(model_metrics[name]["display_name"] for name in family_models))
    parse_headers = ("Family", *model_names)
    guess_headers = ("Family", "Blind correct / tasks", "Blind accuracy (95% Wilson CI)", "Analytical chance",
                     "Majority (in-sample)", "Blind parse failures / tasks (rate)", *live)
    prior_notes = [priors["majority_note"], scale_chance_note, *priors["findings"].values(), priors["future_version"]]
    scale_comparison_rows = []
    if "scale_length" in family_chance:
        effective = family_chance["scale_length"]
        for name in live:
            score = model_metrics[name]["by_family"]["scale_length"]
            if score["scored"]:
                scale_comparison_rows.append((name, cell(score), _chance_cell("scale_length", effective),
                                              f'{(score["accuracy"] - effective) * 100:+.1f} pp'))
    priors["tables"]["scale_comparison"] = {"columns": ("Vision model", "Scale-length accuracy", "Effective chance",
                                                       "Accuracy minus chance"), "rows": scale_comparison_rows}
    audit_tables = [priors["tables"]["distribution"], priors["tables"]["scale_ranks"]]
    if scale_comparison_rows:
        audit_tables.append(priors["tables"]["scale_comparison"])
    audit_html = "".join(_table(table["columns"], table["rows"]) for table in audit_tables if table["rows"])
    audit_md = "\n".join(_md_table(table["columns"], table["rows"]) for table in audit_tables if table["rows"])
    progression_headers = ("Family", "Shared tasks", *model_order, "Improves with separated intervals at every step")
    failure_case_headers = ("Model", "Task", "Family", "Correct", "Model answer", "Error category", *knob_levels)
    failure_family_headers = ("Family", *detailed_failures)
    failure_knob_headers = ("Knob", "Level", *detailed_failures)
    failure_knob_note = "Each error rate divides scored failures by all benchmark tasks at that level."
    script_note = "The Devanagari minus Latin 95% CIs combine the two groups' Wilson intervals using Newcombe's method."
    example_headers = ("Model", "Task", "Question", "Correct", "Model answer", "Error category")
    block_headers = ("Vision model", "Block-count accuracy", "Missed tasks")
    example_rows = [(example["model"], example["task_id"], example["question"], example["expected"],
                     example["answer"], example["category"]) for example in examples]
    knob_headers = ("Knob", "Level", *model_names)
    scoring_note = ("Provider request failures are listed separately. Accuracy and Wilson intervals use scored responses. "
                    "The intervals treat task outcomes as independent.")
    limitations = "The maps use synthetic geometry and selected scan artefacts. Tasks can share a map."
    if sum(bool(ids) for ids in config.models.values()) == 1:
        limitations += " All configured live models are from one provider."
    attempts_path = results_dir / "attempts.jsonl"
    attempts = Counter((row["model_id"], row["mode"]) for row in read_jsonl(attempts_path)
                       if row["provider"] != "offline") if attempts_path.is_file() else Counter()
    attempt_rows = [(name, mode, count) for (name, mode), count in attempts.items()]
    attempt_headers = ("Model", "Mode", "API calls")
    attempt_note = f"{attempts.total()} API calls recorded, including smoke checks and retries." if attempts else ""
    mutation_html, mutation_md, mutation_metrics = mutation_section(validation_dir)
    html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<title>NakshaBench Benchmark Report</title><style>{STYLE}</style></head>
<body><header><div><h1>NakshaBench</h1><p>{escape(dataset_note)}</p>
<nav aria-label="Report sections"><a href="#results">Results</a><a href="#variation">Variation</a>
<a href="#priors">Answer priors</a><a href="#errors">Errors</a><a href="#validation">Validation</a>
<a href="#mutation">Mutation</a><a href="#reproduce">Reproduce</a></nav></div></header>
<main>
<section id="results"><h2>Benchmark results</h2><p>{escape(live_note)}</p>{_table(HEADERS, rows)}
<p>{escape(chance_note)} {escape(scoring_note)}</p><p>{escape(priors['majority_note'])} {escape(scale_chance_note)}</p>
{_table(gap_headers, gap_rows) if gap_rows else ""}</section>
<section id="variation"><h2>Performance by family and difficulty</h2>{figures}
<h3>Devanagari versus Latin</h3>{_table(script_headers, script_rows)}<p>{escape(script_note)} {escape(tier_note)}</p>
{''.join(f'<p>{escape(finding)}</p>' for finding in script_findings.values())}
<details><summary>Accuracy by family</summary>{_table(family_headers, family_rows)}</details>
<details><summary>Parse-failure rates by family</summary>{_table(parse_headers, parse_rows)}</details>
{('<h3>Matched blind comparison by family</h3><p>' + escape(guess_note) + '</p>' + _table(guess_headers, guess_rows)) if guess_rows else ""}
{('<h3>Accuracy across model tiers by family</h3>' + _table(progression_headers, progression_rows)) if progression_rows else ""}
<details><summary>Accuracy by difficulty knob</summary>{_table(knob_headers, knob_rows)}</details></section>
<section id="priors"><h2>Answer-prior audit</h2>{audit_html}
{''.join(f'<p>{escape(note)}</p>' for note in prior_notes if note)}</section>
<section id="errors"><h2>Failure patterns</h2><p>{escape(north_note)}</p>
{_table(("Model", *errors), error_rows)}
{_table(failure_headers, request_issues) if request_issues else ""}
{('<p>' + escape(attempt_note) + '</p>' + _table(attempt_headers, attempt_rows)) if attempts else ""}
{('<h3>Scored failures by family and difficulty</h3>' + _table(failure_family_headers, failure_totals + failure_families)
  + '<p>' + escape(failure_knob_note) + '</p>' + _table(failure_knob_headers, failure_knobs)
  + _table(failure_case_headers, failure_cases)) if detailed_failures else ""}
{('<h3>Shared vision failures</h3><p>' + escape(shared_note) + '</p>' + _table(shared_headers, shared_rows)) if shared_rows else ""}
{('<h3>Block-count failure check</h3><p>' + escape(block_note) + '</p>' + _table(block_headers, block_rows)) if block_rows else ""}
<h3 style="margin-top:24px">Failure gallery</h3><p>{escape(gallery_note)}</p>
{gallery}</section>
<section id="validation"><h2>Validation</h2>{_table(("Check", "Result"), validation_rows)}
<details open><summary>Quality rejections by reason</summary>{_table(("Reason", "Count"), rejected)}</details>
<details><summary>Family-by-knob coverage</summary>{_table(("Family", "Knob", "Counts"), coverage_rows)}</details>
<details><summary>Integer answer histograms</summary>{_table(("Family", "Counts"), integers)}</details>
<details><summary>Road access balance by batch</summary>{_table(("Six-map batch", "Yes", "No"), batches)}</details>
<details><summary>Complete validation record</summary>
<pre>{escape(json.dumps(validation, ensure_ascii=False, indent=2, sort_keys=True))}</pre></details></section>
{mutation_html}
<section><h2>Limitations</h2><p>{escape(limitations)}</p></section>
<section id="reproduce"><h2>Reproduce in Windows PowerShell</h2><pre><code>{escape(REPRODUCE)}</code></pre></section>
</main><footer>Geometry-verified tasks on synthetic cadastral survey sheets.</footer></body></html>
'''
    summary = ("# NakshaBench benchmark results\n\n" + dataset_note + "\n\n" + live_note + "\n\n" +
               _md_table(HEADERS, rows) + "\n" + north_note + "\n\n" + chance_note + "\n\n" + scoring_note + "\n\n" +
               priors["majority_note"] + " " + scale_chance_note + "\n" +
               ("\n## Matched comparisons\n\n" + _md_table(gap_headers, gap_rows) if gap_rows else "") +
               ("\n## Provider request outcomes\n\n" + _md_table(failure_headers, request_issues) if request_issues else "") +
               ("\n## API calls\n\n" + attempt_note + "\n\n" + _md_table(attempt_headers, attempt_rows) if attempts else "") +
               "\n## Accuracy by family\n\n" + _md_table(family_headers, family_rows) +
               "\n## Parse-failure rates by family\n\n" + _md_table(parse_headers, parse_rows) +
               ("\n## Matched blind comparison by family\n\n" + guess_note + "\n\n" + _md_table(guess_headers, guess_rows) if guess_rows else "") +
               "\n## Answer-prior audit\n\n" + audit_md + "\n" + "\n\n".join(note for note in prior_notes if note) + "\n" +
               ("\n## Accuracy across model tiers by family\n\n" + _md_table(progression_headers, progression_rows) if progression_rows else "") +
               "\n## Accuracy by difficulty knob\n\n" + _md_table(knob_headers, knob_rows) +
               "\n## Devanagari versus Latin\n\n" + _md_table(script_headers, script_rows) + "\n" + script_note + " " + tier_note + "\n" +
               "".join(f"\n{finding}\n" for finding in script_findings.values()) +
               ("\n## Scored failures by family and difficulty\n\n" + _md_table(failure_family_headers, failure_totals + failure_families)
                + "\n" + failure_knob_note + "\n\n" + _md_table(failure_knob_headers, failure_knobs)
                + "\n" + _md_table(failure_case_headers, failure_cases)
                if detailed_failures else "") +
               ("\n## Shared vision failures\n\n" + shared_note + "\n\n" + _md_table(shared_headers, shared_rows) if shared_rows else "") +
               ("\n## Block-count failure check\n\n" + block_note + "\n\n" + _md_table(block_headers, block_rows) if block_rows else "") +
               "\n## Failure gallery\n\n" + gallery_note + "\n" +
               ("\n" + _md_table(example_headers, example_rows) if example_rows else "") +
               "\n## Validation\n\n" + _md_table(("Check", "Result"), validation_rows) +
               "\n## Quality rejections by reason\n\n" + _md_table(("Reason", "Count"), rejected) +
               "\n## Limitations\n\n" + limitations + "\n" + mutation_md +
               "\n## Reproduce in Windows PowerShell\n\n```powershell\n" + REPRODUCE + "\n```\n")
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "metrics.json", {
        "tasks_sha256": fingerprint, "accepted": len(tasks), "maps": validation["maps"],
        "direction_tasks": direction_count, "north_probe_count": probe_count, "north_probe_maps": probe_maps,
        "models": model_metrics, "matched_comparisons": comparisons, "analytical_chance": chance,
        "matched_blind_by_family": guess_families,
        "answer_prior_audit": priors,
        "live_evaluation": live_status, "live_failure_gallery": {"displayed": gallery_count, "target": 12},
        "failure_examples": examples, "family_progression": family_progression, "limitations": limitations,
        "shared_vision_failures": shared_cases, "block_count_misses": block_misses,
        "detailed_failures": detailed_failures, "upper_tier_comparison": tier_comparison,
        "script_gap_findings": script_findings,
        "api_calls": {"total": attempts.total(), "columns": attempt_headers, "rows": attempt_rows},
        "mutation": mutation_metrics,
        "human_audit": {"status": human.get("status", "pending"), "summary": human_status},
        "cross_platform": cross_platform,
        "headline": {"columns": HEADERS, "rows": rows},
    })
    html = html.replace("\u2013", "-").replace("\u2014", "-")
    summary = summary.replace("\u2013", "-").replace("\u2014", "-")
    (output / "report.html").write_text(html, encoding="utf-8", newline="\n")
    (output / "summary.md").write_text(summary, encoding="utf-8", newline="\n")
    return summary
