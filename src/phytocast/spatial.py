"""
The role of each grid cell in the spatial split.

- ``holdout``: the cell lies in a held-out block (only used for the spatial test).
- ``buffer``: the cell is outside the held-out blocks but within the buffer
  distance of one, so it is dropped from training. Nearby cells share weather
  and vegetation anomalies, and would let a model see the test area indirectly.
- ``development``: every other cell.

The buffer is measured in degrees as the larger of the latitude and
longitude gaps to the block, so it is a square ring around the block. A cell
exactly on the buffer distance counts as inside it, the cautious choice.
Degrees are shorter in kilometres east-west at high latitudes, so the buffer
is a minimum that Stage 1 checks against the measured spatial correlation of
the anomaly (docs/research_protocol.md, section 5.2).
"""

from phytocast import blocks, config

HOLDOUT = "holdout"
BUFFER = "buffer"
DEVELOPMENT = "development"


def holdout_block_set(held_out=None):
    """All held-out blocks as one set. Defaults to the registered assignment."""
    held_out = held_out or blocks.holdout_blocks()

    return {block for region_blocks in held_out.values() for block in region_blocks}


def cell_role(lat, lon, held_out_blocks, buffer_degrees=config.BUFFER_DEGREES):
    """The role of one cell centre: HOLDOUT, BUFFER or DEVELOPMENT."""
    if blocks.block_of(lat, lon) in held_out_blocks:
        return HOLDOUT

    size = config.BLOCK_SIZE_DEGREES
    reach = config.tenths(buffer_degrees)
    lat10, lon10 = config.tenths(lat), config.tenths(lon)

    for block in held_out_blocks:
        lat_low, lon_low = block.lat_min * 10, block.lon_min * 10
        lat_high, lon_high = lat_low + size * 10, lon_low + size * 10

        if lat_low - reach <= lat10 <= lat_high + reach and lon_low - reach <= lon10 <= lon_high + reach:
            return BUFFER

    return DEVELOPMENT


def development_cells(cells, held_out_blocks, buffer_degrees=config.BUFFER_DEGREES):
    """The cells that may be used for training: neither held out nor inside the buffer."""
    return [
        (lat, lon) for lat, lon in cells
        if cell_role(lat, lon, held_out_blocks, buffer_degrees) == DEVELOPMENT
    ]
