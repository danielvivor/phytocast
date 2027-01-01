"""Tests for the 16-day composite calendar (phytocast.composites)."""

from datetime import date, timedelta

import pytest

from phytocast import composites as calendar, config
from phytocast.composites import Composite


def test_a_year_has_23_composites():
    assert calendar.COMPOSITES_PER_YEAR == 23
    assert len(calendar.composites_in_year(2001)) == 23


def test_first_composites_start_on_the_documented_days():
    assert Composite(2001, 1).start == date(2001, 1, 1)
    assert Composite(2001, 2).start == date(2001, 1, 17)
    assert Composite(2001, 4).start == date(2001, 2, 18)     # day 49
    assert Composite(2001, 23).start == date(2001, 12, 19)   # day 353


def test_the_last_composite_is_short_and_length_depends_on_leap_years():
    length = lambda c: (c.end - c.start).days + 1

    assert length(Composite(2001, 23)) == 13     # 353 to 365
    assert length(Composite(2000, 23)) == 14     # 353 to 366 in a leap year
    assert length(Composite(2001, 5)) == 16


def test_composites_have_no_gaps_and_no_overlaps_across_years():
    sequence = [c for year in (2000, 2001, 2002, 2003, 2004) for c in calendar.composites_in_year(year)]

    for earlier, later in zip(sequence, sequence[1:]):
        assert later.start == earlier.end + timedelta(days=1)


def test_every_date_belongs_to_exactly_one_composite():
    day = date(2023, 12, 1)

    while day <= date(2024, 2, 1):
        composite = calendar.composite_of(day)

        assert composite.start <= day <= composite.end
        day += timedelta(days=1)


def test_known_dates_map_to_the_right_composite():
    assert calendar.composite_of(date(2001, 1, 1)) == Composite(2001, 1)
    assert calendar.composite_of(date(2001, 1, 16)) == Composite(2001, 1)
    assert calendar.composite_of(date(2001, 1, 17)) == Composite(2001, 2)
    assert calendar.composite_of(date(2001, 12, 31)) == Composite(2001, 23)
    assert calendar.composite_of(date(2000, 12, 31)) == Composite(2000, 23)   # day 366


def test_issue_time_is_the_end_of_the_period():
    composite = Composite(2010, 7)

    assert composite.issue_time == composite.end


def test_shift_crosses_year_boundaries_in_both_directions():
    assert calendar.shift(Composite(2001, 23), 1) == Composite(2002, 1)
    assert calendar.shift(Composite(2002, 1), -1) == Composite(2001, 23)
    assert calendar.shift(Composite(2001, 22), 4) == Composite(2002, 3)


@pytest.mark.parametrize("steps", [-30, -4, -1, 0, 1, 4, 23, 50])
def test_shifting_forward_and_back_returns_to_the_start(steps):
    start = Composite(2010, 9)

    assert calendar.shift(calendar.shift(start, steps), -steps) == start


def test_target_of_follows_the_horizon():
    issued = Composite(2015, 10)

    assert calendar.target_of(issued, 1) == Composite(2015, 11)
    assert calendar.target_of(issued, 4) == Composite(2015, 14)


def test_the_targets_lie_about_16_to_64_days_ahead():
    issued = Composite(2015, 10)

    for horizon in config.HORIZONS:
        target = calendar.target_of(issued, horizon)
        days_ahead = (target.end - issued.end).days

        assert days_ahead == horizon * config.COMPOSITE_DAYS


def test_targets_always_come_after_the_issue_time():
    for composite in calendar.composites_in_year(2019):
        for horizon in config.HORIZONS:
            assert calendar.target_of(composite, horizon).start > composite.issue_time


def test_invalid_composite_numbers_are_rejected():
    for bad in (0, 24, -1):
        with pytest.raises(ValueError):
            Composite(2001, bad)
