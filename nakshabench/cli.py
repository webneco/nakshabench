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
