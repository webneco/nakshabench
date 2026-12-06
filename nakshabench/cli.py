"""NakshaBench command line."""
from hashlib import sha256
from pathlib import Path
from shutil import copyfile

import typer

from nakshabench.config import DEFAULT_CONFIG, load_config
from nakshabench.generate.pipeline import generate as generate_dataset, validate as validate_dataset
from nakshabench.io import read_json, read_jsonl, write_json

app = typer.Typer(no_args_is_help=True, pretty_exceptions_show_locals=False, help="Generate and evaluate synthetic cadastral maps.")


@app.callback()
def main() -> None:
    """NakshaBench benchmark tools."""


@app.command()
def selftest(root: Path = Path("."), evidence_dir: Path | None = None) -> None:
    """Run the offline acceptance check against the frozen benchmark."""
    from nakshabench.qa.selftest import run_selftest

    if not run_selftest(root, evidence_dir):
        raise typer.Exit(1)


@app.command()
def mutate(root: Path = Path("."), dataset: Path = Path("data"),
           out: Path = Path("validation/mutation_report.json"), config: Path = DEFAULT_CONFIG) -> None:
    """Corrupt accepted tasks and verifier code, then measure detection."""
    from nakshabench.qa.mutation import run_mutations

    report = run_mutations(root, dataset, load_config(config))
    write_json(out, report)
    for name, part in report["parts"].items():
        row = part["overall"]
        eligible = row["mutants"] - row["equivalent_excluded"]
        typer.echo(f'{name}: detected {row["detected"]}/{eligible}, survived {row["survived"]}, '
                   f'equivalent excluded {row["equivalent_excluded"]}')
    if report["status"] != "pass":
        raise typer.Exit(1)


@app.command()
def generate(seed: int | None = None, out: Path = Path("data"), config: Path = DEFAULT_CONFIG,
             maps: int | None = None, tasks: int | None = None) -> None:
    """Generate maps, questions, answer keys and validation evidence."""
    settings = load_config(config, seed=seed, n_maps=maps, n_tasks=tasks)
    summary = generate_dataset(settings, out)
    typer.echo(f'{summary["accepted"]} tasks accepted across {summary["maps"]} maps in {out}')


@app.command()
def validate(out: Path = Path("data"), config: Path = DEFAULT_CONFIG, repeat: bool = False,
             seed: int | None = None, cross_platform: bool = False, comparison_out: Path | None = None) -> None:
    """Validate the dataset manifest and optionally regenerate it independently."""
    previous = read_json(out / "validation" / "validation_summary.json")
    settings = load_config(config, seed=seed if seed is not None else previous["seed"],
                           n_maps=previous["maps"], n_tasks=previous["accepted"])
    if comparison_out is not None and not cross_platform:
        raise typer.BadParameter("--comparison-out requires --cross-platform")
    summary = validate_dataset(out, settings, repeat, cross_platform=cross_platform)
    if cross_platform:
        comparison = summary["cross_platform"]
        if comparison_out is not None:
            write_json(comparison_out, comparison)
        typer.echo(f'Cross-platform comparison passed for {comparison["tasks"]} tasks, '
                   f'{comparison["decoded_images"]} decoded images and {comparison["metadata_files"]} metadata files.')
        return
    typer.echo(f'Validated {summary["accepted"]} tasks. Determinism: {summary["determinism"]["status"]}.')


@app.command()
def evaluate(models: str = "all", tasks: Path = Path("data/tasks.jsonl"),
             results: Path = Path("results"), config: Path = DEFAULT_CONFIG, smoke: bool = False) -> None:
    """Evaluate configured models or the offline adapters."""
    from nakshabench.evaluate.runner import run_evaluation, run_live_evaluation, selected_models

    settings = load_config(config)
    if models == "live" and not smoke:
        report = run_live_evaluation(tasks, results, settings)
        typer.echo(f'Live evaluation: {report["status"]}.')
        for message in report["issues"]:
            typer.echo(message)
        for name, record in report["models"].items():
            typer.echo(f'{name}: {record["status"]}.')
        return
    if models == "live" and smoke:
        models = ",".join(model for ids in settings.models.values() for model in ids)
    chosen = selected_models(settings, models)
    index = run_evaluation(tasks, results, settings, chosen, smoke=smoke)
    for model in chosen:
        name = model.display_name
        record = index["models"][name]
        typer.echo(f'{name}: {record["correct"]}/{record["total"]} ({record["call_errors"]} errors)')
        if smoke:
            for row in read_jsonl(results / record["file"]):
                answer = row["error"] or repr(row["parsed_answer"])
                typer.echo(f'{row["task_id"]}: {answer}')


@app.command()
def baselines(tasks: Path = Path("data/tasks.jsonl"), results: Path = Path("results"),
              config: Path = DEFAULT_CONFIG, blind: bool = True, best_guess: bool = False) -> None:
    """Compute random, majority and question-only baselines."""
    from nakshabench.evaluate.baselines import run_baselines

    baseline = run_baselines(tasks, results, load_config(config), blind=blind, best_guess=best_guess)
    mode = "blind_guess" if best_guess else "blind"
    typer.echo(f'Effective chance: {baseline["chance"]["rate"]:.1%}. Blind: {baseline[mode]["status"]}.')


@app.command()
def audit(n: int = 30, tasks: Path = Path("data/tasks.jsonl"),
          out: Path = Path("reports/human_audit.html"), config: Path = DEFAULT_CONFIG) -> None:
    """Build an offline, answer-key-free human audit."""
    from nakshabench.audit.human import build_audit

    selected = build_audit(tasks, out, n, load_config(config).seed)
    typer.echo(f"Human audit with {len(selected)} questions written to {out}")


@app.command("audit-score")
def audit_score(answers: Path, tasks: Path = Path("data/tasks.jsonl"),
                out: Path = Path("validation/human_audit.json")) -> None:
    """Score the answers JSON exported from the offline audit."""
    from nakshabench.audit.human import score_audit

    score = score_audit(answers, tasks, out)
    typer.echo(f'Human audit {score["status"]}: {score["correct"]}/{score["total"]}')


@app.command()
def report(tasks: Path = Path("data/tasks.jsonl"), results: Path = Path("results"),
           validation: Path = Path("validation"), out: Path = Path("reports"),
           config: Path = DEFAULT_CONFIG) -> None:
    """Build the standalone benchmark report and Markdown summary."""
    from nakshabench.report.build import build_report

    build_report(tasks, results, validation, out, load_config(config))
    typer.echo(f"Report and summary written to {out}")


@app.command("all")
def run_all(models: str = "all", out: Path = Path("data"), results: Path = Path("results"),
            validation: Path = Path("validation"), reports: Path = Path("reports"),
            config: Path = DEFAULT_CONFIG, seed: int | None = None, maps: int | None = None,
            tasks: int | None = None, repeat: bool = True) -> None:
    """Generate, verify, evaluate and report in one command."""
    from nakshabench.audit.human import build_audit
    from nakshabench.evaluate.baselines import run_baselines
    from nakshabench.evaluate.runner import run_evaluation, selected_models
    from nakshabench.report.build import build_report

    settings = load_config(config, seed=seed, n_maps=maps, n_tasks=tasks)
    chosen = selected_models(settings, models)
    assets = out / "tasks.jsonl"
    typer.echo(f"Generating {settings.n_maps} maps and {settings.n_tasks} accepted tasks")
    generate_dataset(settings, out)
    typer.echo("Validating dataset and checking reproducibility" if repeat else "Validating dataset")
    summary = validate_dataset(out, settings, repeat)
    validation.mkdir(parents=True, exist_ok=True)
    for filename in ("validation_summary.json", "rejections.jsonl", "passed_not_sampled.jsonl", "never_sampled.jsonl"):
        source = out / "validation" / filename
        target = validation / filename
        if source.resolve() != target.resolve():
            copyfile(source, target)
    human_path = validation / "human_audit.json"
    if not human_path.exists() or read_json(human_path).get("status") == "pending":
        write_json(human_path, {"status": "pending", "tasks_sha256": sha256(assets.read_bytes()).hexdigest()})
    typer.echo("Evaluating " + ", ".join(model.display_name for model in chosen))
    index = run_evaluation(assets, results, settings, chosen)
    reference = run_baselines(assets, results, settings, blind=any(model.provider != "offline" for model in chosen))
    build_audit(assets, reports / "human_audit.html", min(30, summary["accepted"]), settings.seed)
    build_report(assets, results, validation, reports, settings)
    typer.echo(f'{summary["accepted"]} accepted. Determinism: {summary["determinism"]["status"]}. '
               f'Blind: {reference["blind"]["status"]}.')
    for name, measure in index["models"].items():
        typer.echo(f'{name}: {measure["correct"]}/{measure["total"]}')
    typer.echo(f"Report: {reports / 'report.html'}")
