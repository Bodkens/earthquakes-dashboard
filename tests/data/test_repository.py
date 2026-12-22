"""Tests for selecting events."""

from datetime import date

import numpy as np
import pandas as pd
import pytest

from quakes.data import repository
from quakes.data.filters import AREAS, NORTH_AMERICA, Filters, WORLD
from quakes.data.filters import _points_in_polygon
from quakes.data.repository import (
    DataRepository,
    get_repository,
    set_repository,
)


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


@pytest.mark.parametrize(
    ("continent", "longitude", "latitude"),
    [
        ("Africa", 30, 0),
        ("Asia", 103, 35),
        ("Europe", 10, 50),
        ("North America", -100, 40),
        ("South America", -70, -15),
        ("Oceania", 133, -25),
        ("Antarctica", 0, -85),
    ],
)
def test_continent_boundaries_include_land_and_exclude_ocean(
    events: pd.DataFrame, continent: str, longitude: float, latitude: float
) -> None:
    """Each continent includes an interior point and excludes an ocean point."""
    sample = events.iloc[:2].copy()
    sample.loc[sample.index[0], ["longitude", "latitude"]] = [longitude, latitude]
    sample.loc[sample.index[1], ["longitude", "latitude"]] = [0, -20]
    selected = DataRepository(sample).select(Filters(min_magnitude=0, region=continent))
    assert ids(selected) == {sample.iloc[0]["id"]}


def test_world_includes_every_event(events: pd.DataFrame) -> None:
    """World bypasses continent boundaries and includes the complete input."""
    assert ids(DataRepository(events).select(Filters(min_magnitude=-3, region=WORLD))) == ids(
        events
    )


def test_north_america_includes_its_continents_and_islands(events: pd.DataFrame) -> None:
    """North America includes US, Canadian, Mexican and Caribbean land, not South America."""
    sample = events.iloc[:6].copy()
    coordinates = [
        (-100, 40),
        (-120, 55),
        (-100, 20),
        (-79, 22),
        (-70, -15),
        (-20, 0),
    ]
    for index, (longitude, latitude) in zip(sample.index, coordinates):
        sample.loc[index, ["longitude", "latitude"]] = [longitude, latitude]
    assert ids(
        DataRepository(sample).select(Filters(min_magnitude=0, region=NORTH_AMERICA))
    ) == set(sample.iloc[:4]["id"])


def test_russia_is_split_between_europe_and_asia(events: pd.DataFrame) -> None:
    """The Asian part of Russia is not classified as Europe by country label alone."""
    sample = events.iloc[:2].copy()
    sample.loc[sample.index[0], ["longitude", "latitude"]] = [40, 60]
    sample.loc[sample.index[1], ["longitude", "latitude"]] = [100, 60]
    repo = DataRepository(sample)
    assert ids(repo.select(Filters(min_magnitude=0, region="Europe"))) == {
        sample.iloc[0]["id"]
    }
    assert ids(repo.select(Filters(min_magnitude=0, region="Asia"))) == {
        sample.iloc[1]["id"]
    }


def test_offshore_points_outside_the_outline_are_unassigned(
    events: pd.DataFrame,
) -> None:
    """Events well offshore are not assigned to a continent by nearest-land logic."""
    sample = events.iloc[:2].copy()
    sample.loc[sample.index[0], ["longitude", "latitude"]] = [-30, 50]
    sample.loc[sample.index[1], ["longitude", "latitude"]] = [-153, 19]
    assert DataRepository(sample).select(
        Filters(min_magnitude=0, region="Europe")
    ).empty
    assert DataRepository(sample).select(
        Filters(min_magnitude=0, region=NORTH_AMERICA)
    ).empty


def test_continent_outline_boundary_is_included(events: pd.DataFrame) -> None:
    """An event exactly on the Europe outline remains included."""
    sample = events.iloc[:1].copy()
    sample.loc[sample.index[0], ["longitude", "latitude"]] = [60, 50]
    assert len(
        DataRepository(sample).select(Filters(min_magnitude=0, region="Europe"))
    ) == 1


def test_oceania_date_line_is_handled(events: pd.DataFrame) -> None:
    """Fiji islands on both sides of 180 degrees belong to the same continent."""
    sample = events.iloc[:4].copy()
    coordinates = [(179.5, -16.5), (-179.9, -16.3), (177.8, -17.8), (179.5, 0)]
    for index, (longitude, latitude) in zip(sample.index, coordinates):
        sample.loc[index, ["longitude", "latitude"]] = [longitude, latitude]
    selected = DataRepository(sample).select(Filters(min_magnitude=0, region="Oceania"))
    assert ids(selected) == set(sample.iloc[:3]["id"])


def test_asia_date_line_is_handled(events: pd.DataFrame) -> None:
    """Asian territory on both sides of the date line stays in Asia."""
    sample = events.iloc[:2].copy()
    sample.loc[sample.index[0], ["longitude", "latitude"]] = [179, 65]
    sample.loc[sample.index[1], ["longitude", "latitude"]] = [-175, 66]
    assert ids(DataRepository(sample).select(Filters(min_magnitude=0, region="Asia"))) == ids(
        sample
    )


def test_polygon_boundary_points_are_included() -> None:
    """Points exactly on polygon edges remain part of the selected area."""
    ring = ((0, 0), (1, 0), (1, 1), (0, 1), (0, 0))
    longitude = np.array([0, 0.5, 1.1])
    latitude = np.array([0.5, 0, 0.5])
    assert list(_points_in_polygon(longitude, latitude, ring)) == [True, True, False]


@pytest.mark.parametrize("region", AREAS)
def test_empty_event_table(events: pd.DataFrame, region: str) -> None:
    """All region filters return an empty table for empty input."""
    assert DataRepository(events.iloc[:0]).select(Filters(min_magnitude=-3, region=region)).empty


def test_filters_combine(events: pd.DataFrame) -> None:
    """An event must match every filter."""
    filters = Filters(date(2025, 5, 6), date(2025, 5, 6), 2.5, NORTH_AMERICA)
    assert ids(DataRepository(events).select(filters)) == {"e10", "e11", "e12"}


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
