"""Tests for cell roles, the buffer, and rules L4 and L5."""

import pytest

from phytocast import blocks, config, leakage, spatial
from phytocast.leakage import LeakageError

HELD = spatial.holdout_block_set()

# Held-out block lat+45_lon+015 covers latitude 45 to 50 and longitude 15 to 20.


def test_the_held_out_blocks_are_the_registered_four():
    assert {b.id for b in HELD} == {
        "lat+35_lon-010", "lat+40_lon+000", "lat+45_lon+015", "lat+50_lon+015",
    }


def test_a_cell_inside_a_held_out_block_is_holdout():
    assert spatial.cell_role(47.0, 17.0, HELD) == spatial.HOLDOUT
    assert spatial.cell_role(37.0, -7.0, HELD) == spatial.HOLDOUT


def test_a_faraway_cell_is_development():
    assert spatial.cell_role(52.5, 8.0, HELD) == spatial.DEVELOPMENT      # west Germany
    assert spatial.cell_role(42.5, -5.0, HELD) == spatial.DEVELOPMENT     # near Burgos


def test_madrid_is_in_the_buffer_of_the_south_west_iberian_block():
    """Madrid is only 1.3 degrees east of the held-out block at 35-40 N, 10-5 W."""
    assert spatial.cell_role(40.4, -3.7, HELD) == spatial.BUFFER


def test_the_buffer_reaches_exactly_two_degrees_and_no_further():
    assert spatial.cell_role(47.0, 14.0, HELD) == spatial.BUFFER          # 1.0 west
    assert spatial.cell_role(47.0, 13.0, HELD) == spatial.BUFFER          # 2.0 west, on the line
    assert spatial.cell_role(47.0, 12.9, HELD) == spatial.DEVELOPMENT     # 2.1 west


def test_the_buffer_is_a_square_ring_including_corners():
    assert spatial.cell_role(43.0, 13.0, HELD) == spatial.BUFFER          # 2 south and 2 west
    assert spatial.cell_role(42.9, 13.0, HELD) == spatial.DEVELOPMENT


def test_a_cell_on_the_upper_edge_belongs_to_the_next_block_and_is_in_the_buffer():
    assert spatial.cell_role(47.0, 20.0, HELD) == spatial.BUFFER          # block to the east is not held out
    assert spatial.cell_role(44.9, 17.0, HELD) == spatial.BUFFER


def test_a_cell_in_one_held_out_block_is_holdout_even_if_near_another():
    assert spatial.cell_role(50.0, 17.0, HELD) == spatial.HOLDOUT


def test_buffer_of_zero_removes_only_the_held_out_cells():
    assert spatial.cell_role(47.0, 14.9, HELD, buffer_degrees=0) == spatial.DEVELOPMENT


def test_a_wider_buffer_removes_more():
    assert spatial.cell_role(47.0, 12.0, HELD, buffer_degrees=3.0) == spatial.BUFFER
    assert spatial.cell_role(47.0, 12.0, HELD) == spatial.DEVELOPMENT


def test_development_cells_exclude_holdout_and_buffer():
    cells = [(47.0, 17.0), (47.0, 14.0), (52.5, 8.0), (42.5, -5.0)]

    assert spatial.development_cells(cells, HELD) == [(52.5, 8.0), (42.5, -5.0)]


def test_every_pilot_cell_gets_exactly_one_role_and_the_counts_make_sense():
    counts = {spatial.HOLDOUT: 0, spatial.BUFFER: 0, spatial.DEVELOPMENT: 0}
    total = 0

    for region in config.PILOT_REGIONS:
        for lat10 in range(config.tenths(region.lat_min), config.tenths(region.lat_max)):
            for lon10 in range(config.tenths(region.lon_min), config.tenths(region.lon_max)):
                counts[spatial.cell_role(lat10 / 10, lon10 / 10, HELD)] += 1
                total += 1

    assert sum(counts.values()) == total
    assert all(count > 0 for count in counts.values())
    assert counts[spatial.DEVELOPMENT] > counts[spatial.HOLDOUT]      # enough left to train on


# ----------------------------------------------------------------------
# L4 and L5
# ----------------------------------------------------------------------

def test_l4_passes_when_training_cells_are_outside_the_buffer():
    leakage.check_training_buffer([(52.5, 8.0), (42.5, -5.0)], HELD)


def test_l4_rejects_a_training_cell_in_the_buffer():
    with pytest.raises(LeakageError, match="L4 violated: 1 training cells"):
        leakage.check_training_buffer([(52.5, 8.0), (47.0, 14.0)], HELD)


def test_l4_respects_a_smaller_buffer_setting():
    leakage.check_training_buffer([(47.0, 14.0)], HELD, buffer_degrees=0.5)     # 1 degree away is now outside


def test_l5_passes_when_no_held_out_cell_is_used():
    leakage.check_no_holdout_cells({"training": [(52.5, 8.0)], "tuning": [(42.5, -5.0)]}, HELD)


def test_l5_rejects_a_held_out_cell_in_any_use_and_names_the_use():
    uses = {"training": [(52.5, 8.0)], "calibration": [(47.0, 17.0), (37.0, -7.0)]}

    with pytest.raises(LeakageError, match="L5 violated: calibration: 2 held-out cells"):
        leakage.check_no_holdout_cells(uses, HELD)


def test_l5_reports_every_offending_use():
    uses = {"training": [(47.0, 17.0)], "tuning": [(37.0, -7.0)]}

    with pytest.raises(LeakageError) as error:
        leakage.check_no_holdout_cells(uses, HELD)

    assert "training" in str(error.value) and "tuning" in str(error.value)


def test_cells_chosen_by_development_cells_always_pass_both_rules():
    grid = [(lat10 / 10, lon10 / 10) for lat10 in range(400, 560, 9) for lon10 in range(50, 250, 9)]
    allowed = spatial.development_cells(grid, HELD)

    leakage.check_training_buffer(allowed, HELD)
    leakage.check_no_holdout_cells({"training": allowed}, HELD)
