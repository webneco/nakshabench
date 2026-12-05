"""Identify the number of a plot that contains a named symbol."""
from typing import Iterator

from nakshabench.schemas import Task
from nakshabench.tasks.common import Context, Rejection

FAMILY = "label_symbol"


def propose(context: Context) -> Iterator[Task | Rejection]:
    for symbol in context.scene.symbols:
        yield context.task(FAMILY, symbol.kind,
                           f"What is the plot number of the plot that contains the {symbol.kind} symbol?",
                           "plot_id", context.labels[symbol.plot_id], [symbol.plot_id], target=symbol.kind)
