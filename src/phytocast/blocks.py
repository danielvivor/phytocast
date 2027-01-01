"""
Spatial blocks and the held-out block assignment.

The pilot area is cut into 5 by 5 degree blocks aligned to multiples of 5
degrees. A fixed share of the blocks in each region is held out for the
spatial test, chosen by a seeded, reproducible ranking (see
``holdout_blocks``). Nothing here reads data, so the assignment is fixed
before any download.
"""

import hashlib
import json
import math
from dataclasses import dataclass

from phytocast import config


@dataclass(frozen=True, order=True)
class Block:
    """A block, named by the whole-degree corner with the smallest latitude and longitude."""

    lat_min: int
    lon_min: int

    @property
    def id(self):
        return f"lat{self.lat_min:+03d}_lon{self.lon_min:+04d}"


def block_of(lat, lon):
    """The block that contains a point. Lower edges belong to the block, upper edges to the next."""
    size_tenths = config.BLOCK_SIZE_DEGREES * 10

    return Block(
        lat_min=(config.tenths(lat) // size_tenths) * config.BLOCK_SIZE_DEGREES,
        lon_min=(config.tenths(lon) // size_tenths) * config.BLOCK_SIZE_DEGREES,
    )


def _blocks_overlapping(region):
    """Blocks that share some area with the region (touching along an edge does not count)."""
    size_tenths = config.BLOCK_SIZE_DEGREES * 10
    first_row = config.tenths(region.lat_min) // size_tenths
    last_row = -(-config.tenths(region.lat_max) // size_tenths) - 1    # ceiling, minus one
    first_col = config.tenths(region.lon_min) // size_tenths
    last_col = -(-config.tenths(region.lon_max) // size_tenths) - 1

    return [
        Block(row * config.BLOCK_SIZE_DEGREES, col * config.BLOCK_SIZE_DEGREES)
        for row in range(first_row, last_row + 1)
        for col in range(first_col, last_col + 1)
    ]


def pilot_blocks(regions=config.PILOT_REGIONS):
    """
    Blocks of the pilot area, as {region name: sorted list of blocks}.

    A block may belong to only one region.
    """
    by_region = {region.name: sorted(_blocks_overlapping(region)) for region in regions}

    seen = {}
    for name, blocks in by_region.items():
        for block in blocks:
            if block in seen:
                raise ValueError(f"Block {block.id} belongs to both {seen[block]} and {name}.")
            seen[block] = name

    return by_region


def round_half_up(value):
    """Round .5 upwards (Python's round() goes to the nearest even number)."""
    return math.floor(value + 0.5)


def _rank_key(block, seed):
    """A fixed pseudo-random number for a block, the same on every machine and Python version."""
    return hashlib.sha256(f"{seed}:{block.id}".encode()).hexdigest()


def holdout_blocks(
    blocks_by_region=None,
    fraction=config.HOLDOUT_FRACTION,
    seed=config.SPLIT_SEED,
):
    """
    Choose the blocks held out for the spatial test.

    Each region contributes its own share (rounded half up), so both climates
    are always represented among the held-out blocks. Within a region, blocks
    are ranked by a SHA-256 hash of the seed and the block name, and the
    lowest-ranked are held out. The result does not depend on the order in
    which blocks are listed.

    Returns
    -------
    dict
        {region name: sorted list of held-out blocks}
    """
    blocks_by_region = blocks_by_region or pilot_blocks()
    held_out = {}

    for name, blocks in blocks_by_region.items():
        count = round_half_up(len(blocks) * fraction)
        ranked = sorted(blocks, key=lambda block: _rank_key(block, seed))
        held_out[name] = sorted(ranked[:count])

    return held_out


def split_manifest(seed=config.SPLIT_SEED, fraction=config.HOLDOUT_FRACTION):
    """The complete, human-readable record of the spatial split."""
    blocks_by_region = pilot_blocks()
    held_out = holdout_blocks(blocks_by_region, fraction, seed)

    return {
        "block_size_degrees": config.BLOCK_SIZE_DEGREES,
        "seed": seed,
        "holdout_fraction": fraction,
        "method": "per region, rank blocks by sha256('<seed>:<block id>') and hold out the first "
                  "round_half_up(n_blocks * fraction)",
        "regions": {
            name: {
                "blocks": {
                    block.id: "holdout" if block in held_out[name] else "development"
                    for block in blocks
                }
            }
            for name, blocks in blocks_by_region.items()
        },
    }


def manifest_json(manifest=None):
    """The manifest as stable text, for saving and for comparing against the saved copy."""
    return json.dumps(manifest or split_manifest(), indent=2, sort_keys=True) + "\n"
