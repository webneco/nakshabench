"""NakshaBench command line."""
import typer

app = typer.Typer(no_args_is_help=True, help="Generate and evaluate synthetic cadastral maps.")


@app.callback()
def main() -> None:
    """NakshaBench benchmark tools."""
