"""Tests for spatial blocks and the held-out block assignment."""

from pathlib import Path

from phytocast import blocks, config

ROOT = Path(__file__).resolve().parents[1]


# ----------------------------------------------------------------------
# Which block is a point in
# ----------------------------------------------------------------------

def test_block_of_known_places():
    assert blocks.block_of(52.5, 13.4).id == "lat+50_lon+010"    # Berlin
    assert blocks.block_of(40.4, -3.7).id == "lat+40_lon-005"    # Madrid


def test_lower_edges_belong_to_the_block_and_upper_edges_to_the_next():
    assert blocks.block_of(40.0, 0.0).id == "lat+40_lon+000"
    assert blocks.block_of(39.9, -0.1).id == "lat+35_lon-005"
    assert blocks.block_of(45.0, 5.0).id == "lat+45_lon+005"


def test_negative_coordinates_round_down_not_toward_zero():
    assert blocks.block_of(-0.1, -0.1) == blocks.Block(-5, -5)


def test_block_of_is_not_fooled_by_floating_point():
    assert blocks.block_of(0.1 + 0.2 + 39.7, 0.0).lat_min == 40    # 40.00000000000001


# ----------------------------------------------------------------------
# The pilot blocks
# ----------------------------------------------------------------------

def test_pilot_has_six_iberian_and_eight_central_european_blocks():
    pilot = blocks.pilot_blocks()

    assert len(pilot["iberia"]) == 6
    assert len(pilot["central_europe"]) == 8


def test_no_block_is_listed_twice():
    everything = [b for region in blocks.pilot_blocks().values() for b in region]

    assert len(everything) == len(set(everything))


def test_blocks_only_touching_a_region_edge_are_not_included():
    """Central Europe ends at 55 N and 25 E; the blocks beyond those lines are not pilot blocks."""
    ids = {b.id for b in blocks.pilot_blocks()["central_europe"]}

    assert "lat+55_lon+010" not in ids
    assert "lat+45_lon+025" not in ids


def test_every_cell_of_a_region_falls_in_one_of_its_blocks():
    pilot = blocks.pilot_blocks()

    for region in config.PILOT_REGIONS:
        own = set(pilot[region.name])
        for lat_tenths in range(config.tenths(region.lat_min), config.tenths(region.lat_max), 7):
            for lon_tenths in range(config.tenths(region.lon_min), config.tenths(region.lon_max), 7):
                assert blocks.block_of(lat_tenths / 10, lon_tenths / 10) in own


def test_overlapping_regions_sharing_a_block_are_rejected():
    a = config.Region("a", 40.0, 45.0, 0.0, 5.0)
    b = config.Region("b", 42.0, 48.0, 2.0, 7.0)

    try:
        blocks.pilot_blocks((a, b))
    except ValueError as error:
        assert "belongs to both" in str(error)
    else:
        raise AssertionError("expected an error for a shared block")


# ----------------------------------------------------------------------
# Held-out blocks
# ----------------------------------------------------------------------

def test_round_half_up():
    assert blocks.round_half_up(1.5) == 2
    assert blocks.round_half_up(2.5) == 3      # Python's round() would give 2
    assert blocks.round_half_up(2.4) == 2


def test_each_region_holds_out_its_share():
    held = blocks.holdout_blocks()

    assert len(held["iberia"]) == 2            # 6 blocks x 25% = 1.5, rounded up
    assert len(held["central_europe"]) == 2    # 8 blocks x 25% = 2


def test_held_out_blocks_belong_to_their_region():
    pilot = blocks.pilot_blocks()

    for name, held in blocks.holdout_blocks().items():
        assert set(held) <= set(pilot[name])


def test_assignment_is_reproducible():
    assert blocks.holdout_blocks() == blocks.holdout_blocks()


def test_assignment_does_not_depend_on_listing_order():
    pilot = blocks.pilot_blocks()
    reversed_pilot = {name: list(reversed(b)) for name, b in pilot.items()}

    assert blocks.holdout_blocks(reversed_pilot) == blocks.holdout_blocks(pilot)


def test_different_seeds_give_different_assignments():
    assert blocks.holdout_blocks(seed=1) != blocks.holdout_blocks(seed=2)


def test_the_registered_assignment_has_not_changed():
    """The seeded draw is part of the protocol. If this fails, the assignment moved."""
    held = blocks.holdout_blocks()

    assert [b.id for b in held["iberia"]] == ["lat+35_lon-010", "lat+40_lon+000"]
    assert [b.id for b in held["central_europe"]] == ["lat+45_lon+015", "lat+50_lon+015"]


def test_zero_fraction_holds_out_nothing_and_full_fraction_everything():
    assert all(not b for b in blocks.holdout_blocks(fraction=0).values())

    everything = blocks.holdout_blocks(fraction=1)
    assert everything == blocks.pilot_blocks()


# ----------------------------------------------------------------------
# The saved manifest
# ----------------------------------------------------------------------

def test_saved_manifest_matches_the_code():
    saved = (ROOT / "configs" / "spatial_split.json").read_text(encoding="utf-8")

    assert saved == blocks.manifest_json()


def test_manifest_records_seed_and_every_block_once():
    manifest = blocks.split_manifest()
    listed = [b for region in manifest["regions"].values() for b in region["blocks"]]

    assert manifest["seed"] == config.SPLIT_SEED
    assert len(listed) == len(set(listed)) == 14
    assert sum(
        role == "holdout" for region in manifest["regions"].values() for role in region["blocks"].values()
    ) == 4
