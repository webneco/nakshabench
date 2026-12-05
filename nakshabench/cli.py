"""NakshaBench command line."""
import typer

app = typer.Typer(no_args_is_help=True, pretty_exceptions_show_locals=False, help="Generate and evaluate synthetic cadastral maps.")


@app.callback()
def main() -> None:
    """NakshaBench benchmark tools."""


from pathlib import Path

from nakshabench.config import DEFAULT_CONFIG, load_config
from nakshabench.generate.pipeline import generate as generate_dataset, validate as validate_dataset


@app.command()
def generate(seed: int | None = None, out: Path = Path("data"), config: Path = DEFAULT_CONFIG,
             maps: int | None = None, tasks: int | None = None) -> None:
    """Generate maps, questions, answer keys and validation evidence."""
    settings = load_config(config, seed=seed, n_maps=maps, n_tasks=tasks)
    summary = generate_dataset(settings, out)
    typer.echo(f'{summary["accepted"]} tasks accepted across {summary["maps"]} maps in {out}')


@app.command()
def validate(out: Path = Path("data"), config: Path = DEFAULT_CONFIG, repeat: bool = False,
             seed: int | None = None) -> None:
    """Validate the dataset manifest and optionally regenerate it independently."""
    summary = validate_dataset(out, load_config(config, seed=seed), repeat)
    typer.echo(f'Validated {summary["accepted"]} tasks. Determinism: {summary["determinism"]["status"]}.')


@app.command()
def evaluate(models: str = "all", tasks: Path = Path("data/tasks.jsonl"),
             results: Path = Path("results"), config: Path = DEFAULT_CONFIG) -> None:
    """Evaluate configured models or the offline adapters."""
    from nakshabench.evaluate.runner import run_evaluation, selected_models

    settings = load_config(config)
    index = run_evaluation(tasks, results, settings, selected_models(settings, models))
    for name, record in index["models"].items():
        typer.echo(f'{name}: {record["correct"]}/{record["total"]} ({record["call_errors"]} errors)')


@app.command()
def baselines(tasks: Path = Path("data/tasks.jsonl"), results: Path = Path("results"),
              config: Path = DEFAULT_CONFIG, blind: bool = True) -> None:
    """Compute random, majority and question-only baselines."""
    from nakshabench.evaluate.baselines import run_baselines

    baseline = run_baselines(tasks, results, load_config(config), blind=blind)
    typer.echo(f'Random chance: {baseline["chance"]["rate"]:.1%}. Blind: {baseline["blind"]["status"]}.')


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
