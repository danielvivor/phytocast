"""Tests for the time-based leakage rules (L1 and L3)."""

from datetime import date

import pytest

from phytocast import composites, config, leakage
from phytocast.composites import Composite
from phytocast.leakage import FeatureSpec, LeakageError

ISSUE = Composite(2010, 10)


# ----------------------------------------------------------------------
# L1: inputs available at issue time
# ----------------------------------------------------------------------

def test_inputs_from_the_issue_composite_and_earlier_pass():
    specs = [FeatureSpec(f"ndvi_anomaly_lag{lag}", "ndvi", lag) for lag in range(4)]

    leakage.check_inputs_available(specs, ISSUE)          # no error


def test_an_input_from_a_later_composite_is_rejected():
    future = FeatureSpec("ndvi_next", "ndvi", -1)

    with pytest.raises(LeakageError, match="L1 violated.*ndvi_next"):
        leakage.check_inputs_available([future], ISSUE)


def test_an_input_that_arrives_late_is_rejected_even_if_its_period_is_over():
    """ERA5-Land arrives days after a period ends; a zero delay would be wishful."""
    delayed = FeatureSpec("precip_sum_1", "era5land", lag=0, delay_days=5)

    with pytest.raises(LeakageError, match="precip_sum_1"):
        leakage.check_inputs_available([delayed], ISSUE)


def test_the_same_delayed_input_is_fine_one_composite_earlier():
    delayed = FeatureSpec("precip_sum_1", "era5land", lag=1, delay_days=5)

    leakage.check_inputs_available([delayed], ISSUE)      # no error


def test_every_bad_input_is_named_not_only_the_first():
    specs = [FeatureSpec("a", "ndvi", -1), FeatureSpec("ok", "ndvi", 0), FeatureSpec("b", "ndvi", -2)]

    with pytest.raises(LeakageError) as error:
        leakage.check_inputs_available(specs, ISSUE)

    assert "a (" in str(error.value) and "b (" in str(error.value) and "ok (" not in str(error.value)


def test_the_check_works_across_a_year_boundary():
    first_of_year = Composite(2011, 1)

    leakage.check_inputs_available([FeatureSpec("lag1", "ndvi", 1)], first_of_year)    # reaches into 2010
    with pytest.raises(LeakageError):
        leakage.check_inputs_available([FeatureSpec("lead1", "ndvi", -1)], first_of_year)


def test_available_at_is_the_end_of_the_source_period_plus_delay():
    spec = FeatureSpec("x", "ndvi", lag=2, delay_days=3)

    assert leakage.available_at(spec, ISSUE) == Composite(2010, 8).end + (date(2010, 1, 4) - date(2010, 1, 1))


# ----------------------------------------------------------------------
# L3: training targets must end before evaluation starts
# ----------------------------------------------------------------------

EVALUATION_START = leakage.first_issue_time([2015, 2016])       # end of composite 1 of 2015


def test_first_issue_time_is_the_end_of_the_first_composite():
    assert EVALUATION_START == date(2015, 1, 16)


def test_a_sample_whose_target_ends_before_evaluation_is_allowed():
    assert leakage.training_sample_allowed(Composite(2014, 10), 4, EVALUATION_START)


def test_a_sample_whose_target_reaches_into_evaluation_is_not_allowed():
    assert not leakage.training_sample_allowed(Composite(2014, 23), 1, EVALUATION_START)   # target 2015-01, ends 16 Jan
    assert not leakage.training_sample_allowed(Composite(2014, 22), 4, EVALUATION_START)


def test_a_target_ending_on_the_first_evaluation_day_is_excluded():
    """The rule is 'strictly before', which is the cautious reading."""
    assert leakage.target_end(Composite(2014, 23), 1) == EVALUATION_START
    assert not leakage.training_sample_allowed(Composite(2014, 23), 1, EVALUATION_START)


def test_longer_horizons_cut_off_more_of_the_end_of_training():
    issues = composites.composites_in_year(2014)
    kept = {h: len(leakage.eligible_training_issues(issues, h, EVALUATION_START)) for h in config.HORIZONS}

    assert kept[1] > kept[2] > kept[3] > kept[4]
    assert kept[1] == 22


def test_eligible_issues_always_pass_the_check():
    issues = [c for year in range(2010, 2015) for c in composites.composites_in_year(year)]

    for horizon in config.HORIZONS:
        allowed = leakage.eligible_training_issues(issues, horizon, EVALUATION_START)
        samples = [(issue, horizon) for issue in allowed]

        leakage.check_training_targets(samples, EVALUATION_START)     # no error


def test_check_rejects_and_names_offending_samples():
    samples = [(Composite(2014, 10), 1), (Composite(2014, 23), 2), (Composite(2014, 22), 4)]

    with pytest.raises(LeakageError, match="L3 violated.*2014-23"):
        leakage.check_training_targets(samples, EVALUATION_START)


def test_check_truncates_a_long_list_of_offenders():
    samples = [(Composite(2015, n), 1) for n in range(1, 21)]

    with pytest.raises(LeakageError, match="and 15 more"):
        leakage.check_training_targets(samples, EVALUATION_START)
