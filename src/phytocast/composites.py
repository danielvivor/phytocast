"""
The 16-day composite calendar.

MODIS vegetation composites restart on 1 January every year: composite 1
starts on day 1, composite 2 on day 17, and so on up to composite 23 on day
353, which is cut short by the end of the year. Forecast horizons, issue
times and target periods are all counted in these composites
(docs/research_protocol.md, sections 2 and 3).

This follows the product's documented calendar. It is checked against the
dates in real file names in Stage 1.
"""

import math
from dataclasses import dataclass
from datetime import date, timedelta

from phytocast import config

COMPOSITES_PER_YEAR = math.ceil(366 / config.COMPOSITE_DAYS)     # 23


@dataclass(frozen=True, order=True)
class Composite:
    """One composite period: a year and its number within the year (1 to 23)."""

    year: int
    number: int

    def __post_init__(self):
        if not 1 <= self.number <= COMPOSITES_PER_YEAR:
            raise ValueError(f"Composite number must be 1 to {COMPOSITES_PER_YEAR}, got {self.number}.")

    @property
    def start(self):
        return date(self.year, 1, 1) + timedelta(days=config.COMPOSITE_DAYS * (self.number - 1))

    @property
    def end(self):
        """Last day of the period. The final composite of a year stops on 31 December."""
        if self.number == COMPOSITES_PER_YEAR:
            return date(self.year, 12, 31)

        return self.start + timedelta(days=config.COMPOSITE_DAYS - 1)

    @property
    def issue_time(self):
        """Forecasts from this composite are issued at the end of its period."""
        return self.end

    @property
    def position(self):
        """A single counting number, so that steps across a year boundary are simple sums."""
        return self.year * COMPOSITES_PER_YEAR + (self.number - 1)


def from_position(position):
    year, zero_based = divmod(position, COMPOSITES_PER_YEAR)

    return Composite(year, zero_based + 1)


def composite_of(day):
    """The composite that contains a calendar date."""
    number = (day.timetuple().tm_yday - 1) // config.COMPOSITE_DAYS + 1

    return Composite(day.year, number)


def shift(composite, steps):
    """The composite `steps` periods later (negative for earlier), across year boundaries."""
    return from_position(composite.position + steps)


def composites_in_year(year):
    return [Composite(year, number) for number in range(1, COMPOSITES_PER_YEAR + 1)]


def target_of(composite, horizon):
    """The composite a forecast issued from `composite` is about."""
    return shift(composite, horizon)
