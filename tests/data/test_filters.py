"""Tests for the filter values."""

from dataclasses import FrozenInstanceError
from datetime import date
from typing import Any

import pytest

from quakes.data.filters import UNITED_STATES, WORLD, Filters


@pytest.mark.parametrize("data", [None, {}, {"start_date": None, "min_magnitude": None}])
def test_missing_values_use_defaults(data: dict[str, Any] | None) -> None:
    """An empty store means the whole world from magnitude 4.5."""
    assert Filters.from_store(data) == Filters(None, None, 4.5, WORLD)


def test_from_store_parses_all_values() -> None:
    """Dates may have a time part, and magnitude 0 is kept."""
    filters = Filters.from_store(
        {
            "start_date": "2025-05-01",
            "end_date": "2025-05-03T00:00:00",
            "min_magnitude": 0,
            "region": UNITED_STATES,
        }
    )
    assert filters == Filters(date(2025, 5, 1), date(2025, 5, 3), 0.0, UNITED_STATES)


def test_unknown_region_is_rejected() -> None:
    """A wrong area name fails instead of selecting everything."""
    with pytest.raises(ValueError, match="Atlantis"):
        Filters(region="Atlantis")


def test_filters_are_frozen() -> None:
    """Filter values can't be changed after creation."""
    with pytest.raises(FrozenInstanceError):
        Filters().region = UNITED_STATES  # type: ignore[misc]
