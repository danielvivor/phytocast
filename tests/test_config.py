"""Tests for the project settings, and that they still match the research protocol."""

from pathlib import Path

import pytest

from phytocast import config

PROTOCOL = (Path(__file__).resolve().parents[1] / "docs" / "research_protocol.md").read_text(encoding="utf-8")


# ----------------------------------------------------------------------
# Years
# ----------------------------------------------------------------------

def test_development_and_test_years_do_not_overlap():
    assert not set(config.DEVELOPMENT_YEARS) & set(config.TEST_YEARS)


def test_test_years_come_after_development_years():
    assert max(config.DEVELOPMENT_YEARS) < min(config.TEST_YEARS)


def test_years_have_no_gaps():
    years = config.DEVELOPMENT_YEARS + config.TEST_YEARS
    assert list(years) == list(range(years[0], years[-1] + 1))


# ----------------------------------------------------------------------
# Regions
# ----------------------------------------------------------------------

def test_every_region_is_a_valid_box():
    for region in config.PILOT_REGIONS:
        assert region.lat_min < region.lat_max
        assert region.lon_min < region.lon_max
        assert -90 <= region.lat_min and region.lat_max <= 90
        assert -180 <= region.lon_min and region.lon_max <= 180


def test_region_edges_sit_on_the_grid():
    """Edges that are multiples of the grid step avoid half-cells at the border."""
    for region in config.PILOT_REGIONS:
        for edge in (region.lat_min, region.lat_max, region.lon_min, region.lon_max):
            assert config.tenths(edge) == round(edge / config.GRID_STEP_DEGREES)


def test_regions_do_not_overlap():
    a, b = config.PILOT_REGIONS
    separated = (
        a.lat_max < b.lat_min or b.lat_max < a.lat_min
        or a.lon_max < b.lon_min or b.lon_max < a.lon_min
    )
    assert separated


def test_contains_includes_lower_edges_and_excludes_upper_edges():
    box = config.Region("box", 40.0, 45.0, 0.0, 5.0)

    assert box.contains(40.0, 0.0)      # lower corner is inside
    assert box.contains(44.9, 4.9)
    assert not box.contains(45.0, 2.0)  # upper edges are outside
    assert not box.contains(42.0, 5.0)
    assert not box.contains(42.0, -0.1)


def test_contains_is_not_fooled_by_floating_point():
    box = config.Region("box", 40.0, 45.0, 0.0, 5.0)

    assert box.contains(0.1 + 0.2 + 39.7, 1.0)   # 40.00000000000001 in floating point


def test_known_places_fall_in_the_right_region():
    madrid = (40.4, -3.7)
    berlin = (52.5, 13.4)
    sahara = (25.0, 10.0)

    assert config.IBERIA.contains(*madrid)
    assert config.CENTRAL_EUROPE.contains(*berlin)
    assert not any(region.contains(*sahara) for region in config.PILOT_REGIONS)


# ----------------------------------------------------------------------
# Horizons and split parameters
# ----------------------------------------------------------------------

def test_horizons_cover_two_to_eight_weeks():
    days = [h * config.COMPOSITE_DAYS for h in config.HORIZONS]

    assert min(days) <= 16
    assert max(days) >= 56


def test_holdout_fraction_is_a_proper_fraction():
    assert 0 < config.HOLDOUT_FRACTION < 1


@pytest.mark.parametrize(
    "text",
    [
        "2018 to 2025",
        "2000 to 2017",
        "5° by 5°",
        "20261230",
        "**25%**",
        "**2°**",
    ],
)
def test_settings_still_match_the_protocol(text):
    """If a number here changes, the protocol (and its amendment log) must change too."""
    assert text in PROTOCOL


def test_protocol_numbers_agree_with_the_settings():
    assert str(config.SPLIT_SEED) in PROTOCOL
    assert f"{min(config.TEST_YEARS)} to {max(config.TEST_YEARS)}" in PROTOCOL
    assert f"{min(config.DEVELOPMENT_YEARS)} to {max(config.DEVELOPMENT_YEARS)}" in PROTOCOL
    assert f"{config.BLOCK_SIZE_DEGREES}° by {config.BLOCK_SIZE_DEGREES}°" in PROTOCOL
