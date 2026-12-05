"""Build a portable HTML report and Markdown summary from recorded results."""
from base64 import b64encode
from collections import Counter, defaultdict
from hashlib import sha256
from html import escape
from io import BytesIO
import json
from math import sqrt
from pathlib import Path

from PIL import Image

from nakshabench.config import Config
from nakshabench.evaluate.runner import dataset_file
from nakshabench.io import read_json, read_jsonl
from nakshabench.qa.checks import summarize_candidate_outcomes
from nakshabench.report.charts import FAMILY_NAMES, family_chart, heatmap, knob_chart, plot_style
from nakshabench.schemas import Result, Task
from nakshabench.tasks.sampler import levels

HEADERS = ("Model or baseline", "Accuracy (95% Wilson CI)", "Best family", "Worst family", "Ignored north")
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


def wilson(success: int, total: int) -> tuple[float, float]:
    if total <= 0 or not 0 <= success <= total:
        raise ValueError("Wilson interval requires 0 <= successes <= total and total > 0")
    z = 1.959963984540054
    p = success / total
    denominator = 1 + z * z / total
    center = (p + z * z / (2 * total)) / denominator
    margin = z * sqrt((p * (1 - p) + z * z / (4 * total)) / total) / denominator
    return max(0., center - margin), min(1., center + margin)


def _accuracy(correct: int, count: int) -> str:
    low, high = wilson(correct, count)
    return f"{correct / count:.1%} ({low:.1%} to {high:.1%})"


def _table(headers: tuple[str, ...], rows: list[tuple]) -> str:
    header = "".join(f"<th scope='col'>{escape(column)}</th>" for column in headers)
    body = "".join("<tr>" + "".join(f"<td>{escape(str(value))}</td>" for value in row) + "</tr>" for row in rows)
    return f"<div class='table-wrap'><table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>"


def _md_table(headers: tuple[str, ...], rows: list[tuple]) -> str:
    def line(values: tuple) -> str:
        return "| " + " | ".join(str(value).replace("|", r"\|").replace("\n", " ") for value in values) + " |\n"
    return line(headers) + line(tuple("---" for _ in headers)) + "".join(line(row) for row in rows)


def _family_extremes(tasks: dict[str, Task], rows: dict[str, Result]) -> tuple[str, str]:
    totals: Counter = Counter()
    correct: Counter = Counter()
    for key, result in rows.items():
        family = tasks[key].family
        totals[family] += 1
        correct[family] += result.correct
    scores = {family: correct[family] / total for family, total in totals.items()}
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


def _gallery(tasks: dict[str, Task], series: dict[str, dict[str, Result]], root: Path) -> str:
    groups: dict[str, list[tuple[str, Task, Result]]] = defaultdict(list)
    for name, results in series.items():
        for task_id, result in results.items():
            if not result.correct and not result.error:
                task = tasks[task_id]
                groups[task.family].append((name, task, result))
    chosen = []
    used: set[str] = set()
    for _ in range(12):
        for group in groups.values():
            while group and group[0][1].task_id in used:
                group.pop(0)
            if group and len(chosen) < 12:
                name, task, result = group.pop(0)
                chosen.append((name, task, result))
                used.add(task.task_id)
    cards = []
    for name, task, result in chosen:
        image = _thumbnail(dataset_file(root, task.image_path))
        answer = result.parsed_answer if result.parsed_answer is not None else (result.raw_response.strip()[:300] or "(empty response)")
        cards.append(f"""<article>
<img src="{image}" loading="lazy" alt="Map for {escape(task.family)}">
<p class="tag">{escape(name)} · {escape(result.error_type or "unknown")}</p>
<p>{escape(task.question)}</p>
<p><b>Correct</b> {escape(str(task.answer))}<br><b>Model answer</b> {escape(str(answer))}</p>
</article>""")
    if not cards:
        return "<p>No scored failures are available.</p>"
    return f"<p>{len(cards)} recorded failures.</p><div class='grid'>{''.join(cards)}</div>"


def build_report(tasks_path: Path, results_dir: Path, validation_dir: Path, output: Path, config: Config) -> str:
    task_list = [Task.model_validate(row) for row in read_jsonl(tasks_path)]
    tasks = {task.task_id: task for task in task_list}
    fingerprint = sha256(tasks_path.read_bytes()).hexdigest()
    index_path = results_dir / "index.json"
    index = read_json(index_path) if index_path.is_file() else {}
    if index and index["tasks_sha256"] != fingerprint:
        raise ValueError("Evaluation results describe a different dataset")
    entries = index.get("models", {})
    series = {name: {result.task_id: result for result in (
                  Result.model_validate(row) for row in read_jsonl(dataset_file(results_dir, entry["file"])))}
              for name, entry in entries.items()}
    if any(set(results) != set(tasks) for results in series.values()):
        raise ValueError("Evaluation results are incomplete or contain unknown task IDs")
    baseline_path = results_dir / "baselines.json"
    baseline = read_json(baseline_path) if baseline_path.is_file() else {}
    if baseline and baseline["tasks_sha256"] != fingerprint:
        raise ValueError("Baselines describe a different dataset")
    validation = summarize_candidate_outcomes(read_json(tasks_path.parent / "validation" / "validation_summary.json"))
    human_path = validation_dir / "human_audit.json"
    human = read_json(human_path) if human_path.is_file() else {}
    if human.get("tasks_sha256") != fingerprint:
        human = {}
    if human.get("status") == "partial":
        human_status = f'Pending ({human["answered"]}/{human["total"]} answered)'
    else:
        human_status = _accuracy(human["correct"], human["total"]) if human.get("status") == "complete" else "Pending"

    probe_count = sum(task.is_north_probe for task in task_list)
    direction_count = sum(task.family == "direction" for task in task_list)
    rows: list[tuple] = []
    errors = ("parse_failure", "neighbour_confusion", "off_by_one", "ignored_north",
              "wrong_script_read", "other", "provider_error")
    error_rows = []
    live = {}
    explanation = []
    for name, results in series.items():
        good = sum(result.correct for result in results.values())
        counts = Counter(result.error_type for result in results.values() if result.error_type)
        best, worst = _family_extremes(tasks, results)
        north_count = sum(tasks[key].is_north_probe and result.error_type == "ignored_north"
                          for key, result in results.items())
        north = f"{north_count}/{probe_count} ({north_count / probe_count:.1%})" if probe_count else "n/a"
        visible_name = {"oracle": "Oracle (offline key check)", "random": "Random (offline draw)"}.get(name, name)
        rows.append((visible_name, _accuracy(good, len(results)), best, worst, north))
        error_rows.append((visible_name, *(counts[key] for key in errors)))
        entry = entries[name]
        if entry["provider"] != "offline" and entry["mode"] == "vision":
            live[name] = results
            if "random" in series:
                chance_gap = good / len(results) - sum(row.correct for row in series["random"].values()) / len(results)
                message = f"{name} vision accuracy was {chance_gap:+.1%} versus the observed random draw."
                blind_name = baseline.get("blind", {}).get("model")
                if blind_name in series and entries[blind_name]["model_id"] == entry["model_id"]:
                    blind_gap = good / len(results) - sum(row.correct for row in series[blind_name].values()) / len(results)
                    message += f" The gap versus the same model with question only was {blind_gap:+.1%}."
                explanation.append(message)
    chance = baseline.get("chance", {})
    if chance:
        rows.append(("Random (analytical)", f'{chance["rate"]:.1%} expected', "", "", ""))
    if majority := baseline.get("majority"):
        majority_path = results_dir / "majority.jsonl"
        majority_data = read_jsonl(majority_path)
        majority_rows = {row["task_id"]: Result(task_id=row["task_id"], model_id="majority",
                         provider="offline", prompt_version=config.prompt_version, raw_response="",
                         parsed_answer=row["prediction"], correct=row["correct"], error_type=None,
                         latency_ms=0.) for row in majority_data}
        best, worst = _family_extremes(tasks, majority_rows)
        rows.append(("Family majority (in-sample)", _accuracy(majority["correct"], majority["total"]), best, worst, ""))
    if not any(entry["mode"] == "blind" for entry in entries.values()):
        rows.append(("Blind (question only)", "Pending", "", "", ""))
    rows.append(("Human audit", human_status, "", "", ""))

    dataset_note = (f'{validation["accepted"]} accepted tasks across {validation["maps"]} maps. '
                    f'{validation["verifier_agreement"]["accepted_agreed"]}/{validation["accepted"]} accepted answers '
                    "verified independently.")
    live_note = (" ".join(explanation) if explanation else
                 "Live image-model and question-only results are pending. The oracle reads the checked key, "
                 "and random draws uniformly from the defined answer support.")
    north_note = (f'{probe_count} of {direction_count} direction tasks have a distinct page-up answer. '
                  "The ignored-north rate is measured on those tasks.")
    chance_note = (f'Analytical chance predicts {chance["expected_correct"]:.2f} correct answers. '
                   f'The offline draw produced {chance["random_observed"]} '
                   f'({chance["observed_z_score"]:+.2f} standard deviations).') if chance else ""
    validation_rows = [
        ("Proposals", validation["candidates"]), ("Oversampled for verifier and render QA", validation["oversampled"]),
        ("Accepted", validation["accepted"]), ("Quality rejections", validation["quality_rejections"]["total"]),
        ("Passed all checks but not sampled", validation["passed_not_sampled"]),
        ("Candidates never sampled", validation["never_sampled"]),
        ("Verifier agreement on oversample", f'{validation["verifier_agreement"]["agreed"]}/{validation["oversampled"]}'),
        ("Render QA passes on oversample", f'{validation["render_qa"]["passed"]}/{validation["oversampled"]}'),
        ("Determinism", validation["determinism"]["status"]), ("Perceptual deduplication", validation["dedupe"]["status"]),
        ("Minimum image hash distance", validation["dedupe"]["minimum_hamming"]),
        ("Road access yes rate", f'{validation["balance"]["road_yes_rate"]:.1%}'),
        ("Area comparison first-option rate", f'{validation["balance"]["area_first_rate"]:.1%}'),
        ("Scale choice answers", ", ".join(f"{key} {count}" for key, count in validation["balance"]["scale_letters"].items())),
        ("Plot label vs. area Pearson r", f'{validation["balance"]["plot_label_area_pearson_r"]:.4f}'),
        ("Direction tasks on rotated maps", f'{validation["balance"]["direction_rotated_rate"]:.1%}'),
    ]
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
    if series:
        plot_style()
        chance_src = family_chart(task_list, series, chance.get("per_family", {}))
        knob_src = knob_chart(task_list, series, levels(config))
        figures = (f'<figure><img src="{chance_src}" alt="Accuracy by task family and analytical chance"></figure>'
                   f'<figure><img src="{knob_src}" alt="Accuracy across the five difficulty knobs"></figure>')
        heatmaps = [heatmap(task_list, records, name, list(config.plot_counts)) for name, records in series.items()]
        figures += "<div class='grid'>" + "".join(
            f'<figure><img src="{src}" alt="Family by plot count heatmap for {escape(name)}"></figure>'
            for name, src in zip(series, heatmaps)) + "</div>"
    gallery_series = live or {name: results for name, results in series.items() if name == "random"}
    gallery_note = ("These failures come from live image-model calls." if live else
                    "Live model failure examples are pending. The examples below come from the offline random draw.")
    html = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'">
<title>NakshaBench Benchmark Report</title><style>{STYLE}</style></head>
<body><header><div><h1>NakshaBench</h1><p>{escape(dataset_note)}</p>
<nav aria-label="Report sections"><a href="#results">Results</a><a href="#variation">Variation</a>
<a href="#errors">Errors</a><a href="#validation">Validation</a><a href="#reproduce">Reproduce</a></nav></div></header>
<main>
<section id="results"><h2>Benchmark results</h2><p>{escape(live_note)}</p>{_table(HEADERS, rows)}
<p>{escape(chance_note)} Family majority uses the accepted set to fit its prior. Intervals treat task outcomes as independent.</p></section>
<section id="variation"><h2>Performance by family and difficulty</h2>{figures}</section>
<section id="errors"><h2>Failure patterns</h2><p>{escape(north_note)}</p>
{_table(("Model", *errors), error_rows)}
<h3 style="margin-top:24px">Failure gallery</h3><p>{escape(gallery_note)}</p>
{_gallery(tasks, gallery_series, tasks_path.parent)}</section>
<section id="validation"><h2>Validation</h2>{_table(("Check", "Result"), validation_rows)}
<details open><summary>Quality rejections by reason</summary>{_table(("Reason", "Count"), rejected)}</details>
<details><summary>Family-by-knob coverage</summary>{_table(("Family", "Knob", "Counts"), coverage_rows)}</details>
<details><summary>Integer answer histograms</summary>{_table(("Family", "Counts"), integers)}</details>
<details><summary>Road access balance by batch</summary>{_table(("Six-map batch", "Yes", "No"), batches)}</details>
<details><summary>Complete validation record</summary>
<pre>{escape(json.dumps(validation, ensure_ascii=False, indent=2, sort_keys=True))}</pre></details></section>
<section id="reproduce"><h2>Reproduce in Windows PowerShell</h2><pre><code>{escape(REPRODUCE)}</code></pre></section>
</main><footer>Geometry-verified tasks on synthetic cadastral survey sheets.</footer></body></html>
'''
    summary = ("# NakshaBench benchmark results\n\n" + dataset_note + "\n\n" + live_note + "\n\n" +
               _md_table(HEADERS, rows) + "\n" + north_note + "\n\n" + chance_note + "\n\n"
               "## Validation\n\n" + _md_table(("Check", "Result"), validation_rows) +
               "\n## Quality rejections by reason\n\n" + _md_table(("Reason", "Count"), rejected) +
               "\n## Reproduce in Windows PowerShell\n\n```powershell\n" + REPRODUCE + "\n```\n")
    output.mkdir(parents=True, exist_ok=True)
    (output / "report.html").write_text(html, encoding="utf-8", newline="\n")
    (output / "summary.md").write_text(summary, encoding="utf-8", newline="\n")
    return summary
