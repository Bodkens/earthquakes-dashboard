"""Tests for the filter bar."""

from datetime import date
from typing import Any

import pytest

from quakes.components import filter_bar as bar
from quakes.data.filters import AREAS, Filters

FIRST_DAY = date(2025, 5, 1)
LAST_DAY = date(2025, 5, 6)


def test_controls_show_defaults() -> None:
    """The controls start with the values of the default store."""
    component = bar.filter_bar(FIRST_DAY, LAST_DAY)
    shown = {
        "start_date": component[bar.START_DATE_ID].date,
        "end_date": component[bar.END_DATE_ID].date,
        "min_magnitude": component[bar.MAGNITUDE_ID].value,
        "region": component[bar.REGION_ID].value,
    }
    assert shown == bar.default_values(FIRST_DAY, LAST_DAY)
    assert Filters.from_store(shown) == Filters(FIRST_DAY, LAST_DAY)


def test_control_limits() -> None:
    """Dates stay inside the dataset, magnitudes can be negative and every area is offered."""
    component = bar.filter_bar(FIRST_DAY, LAST_DAY)
    for picker_id in (bar.START_DATE_ID, bar.END_DATE_ID):
        picker: Any = component[picker_id]
        assert (picker.min_date_allowed, picker.max_date_allowed) == ("2025-05-01", "2025-05-06")
    slider: Any = component[bar.MAGNITUDE_ID]
    assert (slider.min, slider.max, slider.step) == (-3, 7, 0.1)
    assert component[bar.REGION_ID].options == list(AREAS)
    assert list(AREAS) == [
        "World",
        "Africa",
        "Asia",
        "Europe",
        "North America",
        "South America",
        "Oceania",
        "Antarctica",
    ]


@pytest.mark.parametrize(
    ("count", "text"), [(0, "0 events shown"), (1, "1 event shown"), (1005, "1,005 events shown")]
)
def test_event_count(count: int, text: str) -> None:
    """The count has a thousands separator and the right word after it."""
    number, words = bar.event_count(count)
    assert number.children + words == text
