"""
Time-based leakage rules, as code.

These implement rules L1, L3, L4 and L5 of docs/research_protocol.md, section 9:

- L1: no input may become available after the issue time.
- L3: no training target period may end on or after the first issue date of
  the evaluation period.
- L4: no training cell may lie inside the buffer of a held-out block.
- L5: held-out blocks never appear in training, tuning or calibration.

Each check raises ``LeakageError`` with a message that names the offenders,
so a mistake stops the run instead of quietly flattering a result. The
remaining rules (L2, L6 and L7) are added in later commits.
"""

from dataclasses import dataclass
from datetime import timedelta

from phytocast import composites, spatial


class LeakageError(Exception):
    """Raised when information from the future could reach a forecast."""


# ----------------------------------------------------------------------
# L1: inputs must be available at issue time
# ----------------------------------------------------------------------

@dataclass(frozen=True)
class FeatureSpec:
    """
    Where one model input comes from.

    Parameters
    ----------
    name : str
        Feature name.
    source : str
        Data source, e.g. "ndvi" or "era5land".
    lag : int
        Composites before the issue composite that the value describes.
        0 is the issue composite itself; 1 is the one before; a negative
        number would be the future.
    delay_days : int
        Days between the end of the source period and the data being usable.
    """

    name: str
    source: str
    lag: int
    delay_days: int = 0


def available_at(spec, issue):
    """The date from which the input can be used, for forecasts issued from composite `issue`."""
    source_period = composites.shift(issue, -spec.lag)

    return source_period.end + timedelta(days=spec.delay_days)


def check_inputs_available(specs, issue):
    """
    L1: raise unless every input is available by the issue time.

    Returns
    -------
    None
        Silent when all inputs are allowed.
    """
    problems = [
        f"{spec.name} (from {spec.source}) is available on {available_at(spec, issue)}, "
        f"after the issue time {issue.issue_time}"
        for spec in specs
        if available_at(spec, issue) > issue.issue_time
    ]

    if problems:
        raise LeakageError("L1 violated: " + "; ".join(problems))


# ----------------------------------------------------------------------
# L3: training targets must be over before evaluation starts
# ----------------------------------------------------------------------

def first_issue_time(evaluation_years):
    """The first issue time in an evaluation period: the end of composite 1 of its first year."""
    return composites.Composite(min(evaluation_years), 1).issue_time


def target_end(issue, horizon):
    """The last day of the period a forecast issued from `issue` is about."""
    return composites.target_of(issue, horizon).end


def training_sample_allowed(issue, horizon, first_evaluation_issue):
    """True if the sample's target period ended strictly before the evaluation period begins."""
    return target_end(issue, horizon) < first_evaluation_issue


def eligible_training_issues(issues, horizon, first_evaluation_issue):
    """The issue composites that may be used for training at this horizon."""
    return [
        issue for issue in issues
        if training_sample_allowed(issue, horizon, first_evaluation_issue)
    ]


def check_training_targets(samples, first_evaluation_issue):
    """
    L3: raise if any training sample's target period reaches the evaluation period.

    Parameters
    ----------
    samples : iterable of (Composite, int)
        The issue composite and horizon of each training sample.
    first_evaluation_issue : date
        First issue time of the evaluation period.
    """
    problems = [
        f"issue {issue.year}-{issue.number:02d}, horizon {horizon}: target ends {target_end(issue, horizon)}"
        for issue, horizon in samples
        if not training_sample_allowed(issue, horizon, first_evaluation_issue)
    ]

    if problems:
        raise LeakageError(
            f"L3 violated: training targets end on or after {first_evaluation_issue}: "
            + "; ".join(problems[:5])
            + (f" (and {len(problems) - 5} more)" if len(problems) > 5 else "")
        )


# ----------------------------------------------------------------------
# L4 and L5: held-out places must stay out of development
# ----------------------------------------------------------------------

def _describe(cells, limit=3):
    shown = ", ".join(f"({lat}, {lon})" for lat, lon in cells[:limit])

    return shown + (f" and {len(cells) - limit} more" if len(cells) > limit else "")


def check_training_buffer(training_cells, held_out_blocks, buffer_degrees=None):
    """L4: raise if any training cell lies inside the buffer of a held-out block."""
    buffer_degrees = spatial.config.BUFFER_DEGREES if buffer_degrees is None else buffer_degrees
    inside = [
        (lat, lon) for lat, lon in training_cells
        if spatial.cell_role(lat, lon, held_out_blocks, buffer_degrees) == spatial.BUFFER
    ]

    if inside:
        raise LeakageError(
            f"L4 violated: {len(inside)} training cells lie within {buffer_degrees} degrees "
            f"of a held-out block: {_describe(inside)}"
        )


def check_no_holdout_cells(cells_by_use, held_out_blocks):
    """
    L5: raise if a held-out cell is used for training, tuning or calibration.

    Parameters
    ----------
    cells_by_use : dict
        {use name: list of (lat, lon)}, for example {"training": [...], "tuning": [...]}.
    """
    problems = []

    for use, cells in cells_by_use.items():
        held = [
            (lat, lon) for lat, lon in cells
            if spatial.cell_role(lat, lon, held_out_blocks) == spatial.HOLDOUT
        ]

        if held:
            problems.append(f"{use}: {len(held)} held-out cells: {_describe(held)}")

    if problems:
        raise LeakageError("L5 violated: " + "; ".join(problems))
