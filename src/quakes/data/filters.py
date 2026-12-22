"""Filter values shared by all pages."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Any, Self

import numpy as np
import pandas as pd

WORLD = "World"
AFRICA = "Africa"
ASIA = "Asia"
EUROPE = "Europe"
NORTH_AMERICA = "North America"
SOUTH_AMERICA = "South America"
OCEANIA = "Oceania"
ANTARCTICA = "Antarctica"
CONTINENTS = (
    AFRICA,
    ASIA,
    EUROPE,
    NORTH_AMERICA,
    SOUTH_AMERICA,
    OCEANIA,
    ANTARCTICA,
)
AREAS = (WORLD, *CONTINENTS)

DEFAULT_MIN_MAGNITUDE = 4.5

type Coordinate = tuple[float, float]
type Polygon = tuple[Coordinate, ...]

CONTINENT_POLYGONS: dict[str, tuple[Polygon, ...]] = {
    AFRICA: (
        (
            (-17, 37), (-9, 36), (1, 37), (11, 34), (20, 33), (33, 31), (35, 25),
            (43, 12), (51, 12), (48, 2), (42, -1), (42, -12), (36, -22),
            (33, -34), (27, -35), (18, -34), (14, -28), (10, -17), (11, -5),
            (8, 5), (2, 5), (-5, 5), (-12, 10), (-17, 15), (-17, 23), (-8, 30),
        ),
        ((49, -12), (51, -17), (49, -25), (46, -26), (44, -21), (45, -15)),
    ),
    ASIA: (
        (
            (60, 70), (50, 65), (45, 55), (40, 50), (40, 42), (36, 41),
            (34, 36), (28, 36), (32, 31), (34, 27), (42, 16), (48, 12),
            (57, 18), (60, 25), (66, 25), (70, 23), (73, 8), (78, 8),
            (80, 15), (88, 21), (95, 20), (97, 5), (105, 0), (110, -10),
            (120, -10), (130, -8), (135, 0), (140, 5), (140, 15), (125, 18),
            (122, 24), (120, 30), (130, 35), (140, 40), (135, 45), (130, 50),
            (140, 55), (150, 58), (165, 60), (180, 62), (180, 70), (165, 72),
            (150, 70), (135, 73), (120, 72), (105, 78), (90, 75), (75, 75),
        ),
        ((129, 31), (132, 34), (136, 34), (141, 38), (145, 44), (142, 46), (135, 43), (130, 38)),
        ((120, 18), (123, 22), (126, 26), (122, 30), (119, 26)),
        ((79, 10), (82, 6), (81, 5), (79, 7)),
        ((-180, 63), (-170, 63), (-168, 66), (-170, 70), (-180, 70)),
    ),
    EUROPE: (
        (
            (-11, 36), (-10, 43), (-9, 50), (-5, 55), (-8, 59), (-7, 64),
            (-2, 67), (5, 71), (15, 72), (25, 71), (32, 70), (40, 68),
            (50, 62), (60, 60), (60, 50), (50, 45), (45, 40), (40, 36),
            (30, 35), (20, 35), (10, 35), (0, 35), (-11, 36),
        ),
        ((-11, 50), (-6, 50), (-5, 55), (-8, 59), (-11, 57)),
        ((-25, 63), (-22, 66), (-18, 66), (-13, 64), (-18, 63)),
    ),
    NORTH_AMERICA: (
        (
            (-168, 52), (-166, 60), (-155, 66), (-145, 70), (-130, 72),
            (-120, 75), (-100, 79), (-80, 76), (-60, 70), (-52, 62),
            (-55, 52), (-60, 47), (-66, 45), (-70, 42), (-75, 35),
            (-80, 25), (-84, 21), (-87, 16), (-92, 14), (-96, 16),
            (-100, 18), (-105, 22), (-110, 25), (-115, 30), (-120, 35),
            (-125, 40), (-130, 50), (-140, 55), (-150, 58),
        ),
        ((-65, 59), (-52, 60), (-42, 64), (-20, 68), (-18, 75), (-30, 84), (-48, 83), (-60, 77), (-55, 70)),
        ((170, 50), (176, 51), (180, 52), (180, 54), (174, 55), (170, 53)),
        ((-180, 52), (-176, 51), (-170, 52), (-170, 54), (-176, 55), (-180, 54)),
        ((-161, 18), (-159, 18), (-154, 19), (-154, 22), (-160, 23), (-161, 18)),
        ((-85, 21), (-80, 21), (-77, 24), (-80, 26), (-84, 25)),
        ((-84, 15), (-82, 8), (-77, 7), (-77, 11), (-80, 16)),
        ((-85, 20), (-74, 20), (-74, 23), (-85, 23)),
        ((-78, 17), (-65, 17), (-65, 21), (-78, 21)),
    ),
    SOUTH_AMERICA: (
        (
            (-81, 12), (-75, 11), (-60, 10), (-50, 5), (-35, -5),
            (-40, -20), (-48, -28), (-54, -34), (-60, -45), (-68, -55),
            (-72, -55), (-76, -45), (-75, -35), (-70, -20), (-75, -10),
            (-80, -5), (-78, 5),
        ),
        ((-92, -1), (-90, 1), (-88, 1), (-89, -2)),
        ((-62, -52), (-58, -52), (-57, -50), (-61, -50)),
    ),
    OCEANIA: (
        (
            (113, -22), (114, -17), (122, -14), (130, -12), (136, -11),
            (141, -14), (145, -15), (150, -20), (153, -28), (151, -38),
            (145, -39), (140, -38), (135, -35), (130, -32), (125, -34),
            (118, -35), (114, -30),
        ),
        ((130, -2), (132, 0), (135, -4), (140, -8), (145, -10), (150, -6), (155, -5), (154, 0), (149, 2), (142, -3), (138, -2), (134, -1)),
        ((166, -34), (174, -34), (178, -38), (176, -42), (170, -47), (166, -44)),
        ((172, -41), (178, -40), (178, -46), (170, -47), (168, -44)),
        ((155, -6), (160, -6), (162, -9), (158, -11), (154, -9)),
        ((166, -16), (170, -14), (171, -19), (167, -21)),
        ((177, -19), (180, -19), (180, -16), (178, -16), (177, -17)),
        ((-180, -17), (-179, -17), (-179, -16), (-180, -16)),
    ),
    ANTARCTICA: (
        (
            (-180, -63), (-150, -67), (-120, -72), (-90, -70), (-60, -68),
            (-30, -74), (0, -71), (30, -69), (60, -70), (90, -67),
            (120, -69), (150, -66), (180, -63), (180, -90), (-180, -90),
        ),
    ),
}


@dataclass(frozen=True)
class Filters:
    """Conditions an event must meet. Both dates are inclusive; None means no limit."""

    start_date: date | None = None
    end_date: date | None = None
    min_magnitude: float = DEFAULT_MIN_MAGNITUDE
    region: str = WORLD

    def __post_init__(self) -> None:
        """Reject an area name that does not exist."""
        if self.region not in AREAS:
            raise ValueError(f"Unknown region {self.region!r}, expected one of {AREAS}")

    @classmethod
    def from_store(cls, data: Mapping[str, Any] | None) -> Self:
        """Build filters from dcc.Store values, using the default for missing ones."""
        values = {key: value for key, value in (data or {}).items() if value is not None}
        return cls(
            start_date=_parse_date(values.get("start_date")),
            end_date=_parse_date(values.get("end_date")),
            min_magnitude=float(values.get("min_magnitude", DEFAULT_MIN_MAGNITUDE)),
            region=values.get("region", WORLD),
        )


def region_mask(longitude: pd.Series, latitude: pd.Series, region: str) -> pd.Series:
    """Return whether each coordinate is inside a simplified continental outline."""
    if region == WORLD:
        return pd.Series(True, index=longitude.index)

    longitude_values = longitude.to_numpy(dtype=float)
    latitude_values = latitude.to_numpy(dtype=float)
    included = np.zeros(len(longitude_values), dtype=bool)
    for polygon in CONTINENT_POLYGONS[region]:
        longitudes = [point[0] for point in polygon]
        latitudes = [point[1] for point in polygon]
        candidates = (
            (longitude_values >= min(longitudes))
            & (longitude_values <= max(longitudes))
            & (latitude_values >= min(latitudes))
            & (latitude_values <= max(latitudes))
        )
        positions = np.flatnonzero(candidates)
        if positions.size:
            included[positions] |= _points_in_polygon(
                longitude_values[positions], latitude_values[positions], polygon
            )
    return pd.Series(included, index=longitude.index)


def _points_in_polygon(
    longitude: np.ndarray, latitude: np.ndarray, polygon: Polygon
) -> np.ndarray:
    """Return points inside or on the outline using a ray-crossing test."""
    inside = np.zeros(len(longitude), dtype=bool)
    boundary = np.zeros(len(longitude), dtype=bool)
    for (x1, y1), (x2, y2) in zip(polygon, (*polygon[1:], polygon[0])):
        cross = (longitude - x1) * (y2 - y1) - (latitude - y1) * (x2 - x1)
        boundary |= (
            (np.abs(cross) <= 1e-9)
            & (longitude >= min(x1, x2))
            & (longitude <= max(x1, x2))
            & (latitude >= min(y1, y2))
            & (latitude <= max(y1, y2))
        )
        if y1 != y2:
            crosses = (y1 > latitude) != (y2 > latitude)
            intersection = x1 + (latitude - y1) * (x2 - x1) / (y2 - y1)
            inside ^= crosses & (longitude < intersection)
    return inside | boundary


def _parse_date(value: str | None) -> date | None:
    """Parse an ISO date, ignoring the time part that Dash date pickers may add."""
    return date.fromisoformat(value[:10]) if value else None
