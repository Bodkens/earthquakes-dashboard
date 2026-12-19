"""Tests for selecting events."""

from datetime import date

import pandas as pd
import pytest

from quakes.data import repository
from quakes.data.filters import NORTH_AMERICA, UNITED_STATES, Filters
from quakes.data.repository import DataRepository, get_repository, set_repository


def ids(events: pd.DataFrame) -> set[str]:
    """Return the ids of a table of events."""
    return set(events["id"])


def test_minimum_magnitude_is_inclusive(events: pd.DataFrame) -> None:
    """Magnitude 4.5 is selected and 4.4 is not."""
    selected = ids(DataRepository(events).select(Filters()))
    assert selected == {"e01", "e03", "e06", "e08", "e09", "e10"}


def test_dates_are_inclusive(events: pd.DataFrame) -> None:
    """The range covers midnight of the first day to the last moment of the last."""
    repo = DataRepository(events)
    one_day = Filters(date(2025, 5, 3), date(2025, 5, 3), 0)
    assert ids(repo.select(one_day)) == {"e07", "e08"}
    first_day = Filters(date(2025, 5, 1), date(2025, 5, 1), 0)
    assert ids(repo.select(first_day)) == {"e01", "e02"}


def test_areas(events: pd.DataFrame) -> None:
    """North America adds the box to the US, including US events outside the box."""
    repo = DataRepository(events)
    us = {"e01", "e02", "e03", "e04", "e11", "e12"}
    assert ids(repo.select(Filters(min_magnitude=0, region=UNITED_STATES))) == us
    assert ids(repo.select(Filters(min_magnitude=0, region=NORTH_AMERICA))) == us | {"e05", "e10"}
    assert len(repo.select(Filters(min_magnitude=0))) == 12


def test_filters_combine(events: pd.DataFrame) -> None:
    """An event must match every filter."""
    filters = Filters(date(2025, 5, 2), date(2025, 5, 6), 2.5, UNITED_STATES)
    assert ids(DataRepository(events).select(filters)) == {"e03", "e11", "e12"}


def test_selection_is_independent(events: pd.DataFrame) -> None:
    """Changing a selection or an event leaves the shared table as it was."""
    original = events.copy(deep=True)
    repo = DataRepository(events)
    selected = repo.select(Filters(min_magnitude=0))
    selected["mag"] = 0.0
    selected.loc[0, "place"] = "changed"
    event = repo.get_event("e06")
    assert event is not None
    event["mag"] = 0.0
    pd.testing.assert_frame_equal(events, original)


def test_date_range(events: pd.DataFrame) -> None:
    """The range goes from the day of the first event to the day of the last."""
    assert DataRepository(events).date_range() == (date(2025, 5, 1), date(2025, 5, 6))


def test_get_event(events: pd.DataFrame) -> None:
    """A known id returns the event and an unknown one returns None."""
    repo = DataRepository(events)
    event = repo.get_event("e06")
    assert event is not None
    assert event["region"] == "Kermadec Islands"
    assert repo.get_event("unknown") is None


def test_shared_repository(events: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> None:
    """The shared repository must be set before it is used."""
    monkeypatch.setattr(repository, "_repository", None)
    with pytest.raises(RuntimeError, match="not loaded"):
        get_repository()
    repo = DataRepository(events)
    set_repository(repo)
    assert get_repository() is repo
