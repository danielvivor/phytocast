"""
Project-wide settings: the pilot area, grid, years and split parameters.

These values implement docs/research_protocol.md. A test checks that the
numbers here still appear in the protocol, so the two cannot drift apart
silently. Change a value only through a dated entry in the protocol's
amendment log.
"""

from dataclasses import dataclass

# ----------------------------------------------------------------------
# Grid
# ----------------------------------------------------------------------

GRID_STEP_DEGREES = 0.1        # ERA5-Land grid; NDVI is aggregated up to it
BLOCK_SIZE_DEGREES = 5         # side of a spatial block, aligned to multiples of 5 degrees

# ----------------------------------------------------------------------
# Years
# ----------------------------------------------------------------------

DEVELOPMENT_YEARS = tuple(range(2000, 2018))   # 2000 to 2017
TEST_YEARS = tuple(range(2018, 2026))          # 2018 to 2025, the final test

# ----------------------------------------------------------------------
# Forecast horizons, in 16-day composites ahead (about 16, 32, 48, 64 days)
# ----------------------------------------------------------------------

HORIZONS = (1, 2, 3, 4)
COMPOSITE_DAYS = 16

# ----------------------------------------------------------------------
# Spatial split
# ----------------------------------------------------------------------

HOLDOUT_FRACTION = 0.25        # share of blocks held out for the spatial test
SPLIT_SEED = 20261230          # fixed once, recorded in the protocol
BUFFER_DEGREES = 2.0           # training cells this close to a held-out block are dropped


# ----------------------------------------------------------------------
# Pilot regions
# ----------------------------------------------------------------------

def tenths(value):
    """Degrees as whole tenths, so comparisons avoid floating-point surprises."""
    return round(value * 10)


@dataclass(frozen=True)
class Region:
    """
    A latitude-longitude box. The lower edges are included and the upper
    edges are not, the same way blocks are cut, so a box that ends on a
    block boundary does not reach into the next block.
    """

    name: str
    lat_min: float
    lat_max: float
    lon_min: float
    lon_max: float

    def contains(self, lat, lon):
        """True if the point lies inside the box (lower edges in, upper edges out)."""
        return (
            tenths(self.lat_min) <= tenths(lat) < tenths(self.lat_max)
            and tenths(self.lon_min) <= tenths(lon) < tenths(self.lon_max)
        )


IBERIA = Region("iberia", lat_min=36.0, lat_max=44.0, lon_min=-10.0, lon_max=3.5)
CENTRAL_EUROPE = Region("central_europe", lat_min=46.0, lat_max=55.0, lon_min=5.0, lon_max=25.0)

PILOT_REGIONS = (IBERIA, CENTRAL_EUROPE)
