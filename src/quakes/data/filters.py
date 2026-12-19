"""Filter values shared by all pages."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from typing import Any, Self

WORLD = "World"
NORTH_AMERICA = "North America"
UNITED_STATES = "United States only"
AREAS = (WORLD, NORTH_AMERICA, UNITED_STATES)

DEFAULT_MIN_MAGNITUDE = 4.5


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


def _parse_date(value: str | None) -> date | None:
    """Parse an ISO date, ignoring the time part that Dash date pickers may add."""
    return date.fromisoformat(value[:10]) if value else None
