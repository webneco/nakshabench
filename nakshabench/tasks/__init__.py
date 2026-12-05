"""Task family registry in a stable order."""
from nakshabench.tasks import adjacency_count, area_compare, block_count, direction, label_symbol, road_access, scale_length

FAMILIES = {
    module.FAMILY: module.propose for module in (
        label_symbol, adjacency_count, area_compare, road_access, scale_length, direction, block_count,
    )
}
