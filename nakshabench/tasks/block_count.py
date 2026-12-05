"""Count the labelled plots in a road-separated block."""
from typing import Iterator

from nakshabench.schemas import Task
from nakshabench.tasks.common import Context, Rejection

FAMILY = "block_count"


def propose(context: Context) -> Iterator[Task | Rejection]:
    low, high = context.config.block_bounds
    for block in context.scene.blocks:
        if block.id not in context.metadata.block_boxes:
            yield context.reject(FAMILY, block.id, "block_marker_missing")
        elif not low <= len(block.members) <= high:
            yield context.reject(FAMILY, block.id, "block_count_out_of_range")
        else:
            yield context.task(FAMILY, block.id, f"How many plots are in block {block.id}?",
                               "integer", len(block.members), block.members, target=block.id)
