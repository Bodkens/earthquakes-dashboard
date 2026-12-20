"""Tests for the display settings and the text of times and depths."""

from typing import Any

import pandas as pd
import pytest

from quakes.components.display import (
    DEFAULT_SETTINGS,
    Display,
    format_date,
    format_depth,
    format_time,
    format_times,
    valid_settings,
)

PRAGUE = Display(timezone="Europe/Prague")


def test_from_store() -> None:
    """Valid values are used as they are."""
    store = {"dark": True, "timezone": "Europe/Prague", "units": "mi", "local_timezone": "x"}
    assert Display.from_store(store) == Display(True, "Europe/Prague", "mi")


@pytest.mark.parametrize(
    "store",
    [None, "text", [], {}, {"dark": "yes", "timezone": "Mars/Base", "units": "feet"},
     {"dark": 1, "timezone": ["UTC"], "units": ["mi"]}, {"timezone": "../etc", "units": None}],
)  # fmt: skip
def test_invalid_store(store: Any) -> None:
    """Missing and invalid values give the defaults."""
    assert Display.from_store(store) == Display(False, "UTC", "km")


@pytest.mark.parametrize("saved", [None, 5, [], {}, {"theme": "pink", "units": ["mi"]}])
def test_invalid_settings(saved: Any) -> None:
    """Missing and invalid settings give the defaults."""
    assert valid_settings(saved) == DEFAULT_SETTINGS


def test_one_invalid_setting() -> None:
    """One invalid setting does not reset the others."""
    saved = {"theme": "dark", "timezone": "moon", "units": "mi", "other": 1}
    assert valid_settings(saved) == {"theme": "dark", "timezone": "utc", "units": "mi"}


def test_city() -> None:
    """The city is the last part of the name of the time zone."""
    zones = ("UTC", "Europe/Prague", "America/Argentina/Buenos_Aires")
    assert [Display(timezone=zone).city for zone in zones] == ["UTC", "Prague", "Buenos Aires"]


def test_format_time() -> None:
    """A time can fall on another day in the chosen time zone."""
    time = pd.Timestamp("2025-05-02 22:30", tz="UTC")
    assert format_time(time, Display()) == "2 May 2025, 22:30"
    assert format_time(time, PRAGUE) == "3 May 2025, 00:30"


def test_format_date_with_or_without_year() -> None:
    """A date can include or omit its year."""
    time = pd.Timestamp("2025-05-02 12:00", tz="UTC")
    assert format_date(time, Display()) == "2 May 2025"
    assert format_date(time, Display(), include_year=False) == "2 May"


def test_format_date_follows_timezone() -> None:
    """Converting the timestamp first can move the displayed date to the next day."""
    time = pd.Timestamp("2025-05-02 22:30", tz="UTC")
    assert format_date(time, PRAGUE) == "3 May 2025"
    assert format_date(time, PRAGUE, include_year=False) == "3 May"


@pytest.mark.parametrize("time", [None, pd.NaT])
def test_format_date_missing_value(time: pd.Timestamp | None) -> None:
    """Missing dates render as an empty string rather than raising."""
    assert format_date(time, Display()) == ""


def test_format_times(events: pd.DataFrame) -> None:
    """A column of times has the same text as single times, plus the zone."""
    times = events["time_utc"]
    expected = [f"{format_time(time, PRAGUE)} (Prague)" for time in times]
    assert list(format_times(times, PRAGUE)) == expected
    assert format_times(times, Display()).str.endswith(" UTC").all()
    assert format_times(times.iloc[:0], PRAGUE).empty


def test_format_depth() -> None:
    """Depths are converted, rounded and written with a real minus sign."""
    assert format_depth(634.188, Display(), 0) == "634 km"
    assert format_depth(634.188, Display(units="mi"), 0) == "394 mi"
    assert format_depth(-1.5, Display()) == "−1.5 km"
