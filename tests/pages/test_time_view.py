"""Tests for the layout and callbacks of the Time page."""

import sys
from types import ModuleType

import pandas as pd
import pytest
from dash import Dash, no_update

from quakes.data.filters import Filters
from quakes.data.repository import DataRepository


def test_page_registration_and_layout(page: ModuleType) -> None:
    """The Time page is registered and follows the mockup's chart hierarchy."""
    import dash

    registration = dash.page_registry[page.__name__]
    assert (registration["path"], registration["name"], registration["title"]) == (
        "/time",
        "Time",
        "Progression in time",
    )
    text = str(page.layout)
    for component in (
        "time-cards",
        "time-daily-legend",
        "daily-chart",
        "magnitude-time-chart",
        "energy-chart",
        "energy-heading",
        "energy-note",
        "time-content",
        "time-empty",
    ):
        assert component in text
    assert text.count("responsive=True") == 3
    assert "className='time-cards'" in text
    assert "className='time-bottom-charts'" in text
    assert "Daily number of events" in text
    assert "Magnitude over time" in text


def test_default_cards_and_chart_data(page: ModuleType) -> None:
    """The sample selection populates the cards and all three charts."""
    shown = page.show_time(None)
    cards = shown["cards"]
    assert shown["hidden"] is False
    assert shown["message"] is None
    assert [card.children[0].children for card in cards] == [
        "Events per day",
        "Busiest day",
        "Magnitude 6 and above",
    ]
    assert cards[0].children[1].children == "1"
    assert cards[0].children[2].children == "average over 6 days"
    assert cards[1].children[1].children == "2 events"
    assert cards[1].children[2].children == "2 May"
    assert cards[2].children[1].children.children == "2"

    daily_bars, average, strong_markers = shown["daily_figure"].data
    assert list(daily_bars.y) == [1, 2, 1, 0, 0, 2]
    assert pd.isna(average.y).all()
    assert len(strong_markers.x) == 2
    ordinary, strong = shown["magnitude_figure"].data
    assert len(ordinary.x) + len(strong.x) == 6
    assert len(shown["energy_figure"].data[0].x) == 6
    assert "Kermadec Islands region" in shown["energy_note"]


def test_filter_changes_update_cards_and_charts_consistently(
    page: ModuleType,
) -> None:
    """A regional filter changes each card and chart using only matching events."""
    shown = page.show_time(
        {
            "start_date": "2025-05-01",
            "end_date": "2025-05-06",
            "min_magnitude": 2.5,
            "region": "United States only",
        }
    )
    cards = shown["cards"]
    assert cards[0].children[1].children == "1"
    assert cards[1].children[1].children == "2 events"
    assert cards[1].children[2].children == "6 May"
    assert cards[2].children[1].children.children == "0"
    daily_bars, _, markers = shown["daily_figure"].data
    assert list(daily_bars.y) == [1, 1, 0, 0, 0, 2]
    assert len(markers.x) == 0
    ordinary, strong = shown["magnitude_figure"].data
    assert len(ordinary.x) + len(strong.x) == 4
    assert len(shown["energy_figure"].data[0].x) == 4


def test_daily_range_includes_quiet_utc_endpoints(page: ModuleType) -> None:
    """The date filter range retains quiet days at both UTC endpoints."""
    shown = page.show_time(
        {
            "start_date": "2025-04-30",
            "end_date": "2025-05-07",
            "min_magnitude": -3,
        }
    )
    bars = shown["daily_figure"].data[0]
    assert list(bars.y) == [0, 2, 4, 2, 0, 0, 4, 0]
    assert pd.Timestamp(bars.x[0]).tz_convert("UTC") == pd.Timestamp(
        "2025-04-30", tz="UTC"
    )
    assert pd.Timestamp(bars.x[-1]).tz_convert("UTC") == pd.Timestamp(
        "2025-05-07", tz="UTC"
    )


def test_display_timezone_changes_hover_but_not_utc_coordinates(
    page: ModuleType, events: pd.DataFrame
) -> None:
    """The local time zone changes hover text but leaves chart dates in UTC."""
    shown = page.show_time(None, {"dark": True, "timezone": "Europe/Prague"})
    ordinary = shown["magnitude_figure"].data[0]
    e08_index = next(
        index for index, text in enumerate(ordinary.text) if "100 km E of Sendai" in text
    )
    assert "4 May 2025, 01:59 (Prague)" in ordinary.text[e08_index]
    plotted_time = pd.Timestamp(ordinary.x[e08_index]).tz_localize("UTC")
    expected_time = events.loc[events["id"] == "e08", "time_utc"].iloc[0]
    assert plotted_time == expected_time
    assert shown["daily_legend"].children[2].children[0].style["background"] == "#f0655f"


def test_callback_selects_filtered_events_once(
    page: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """All displayed values are derived after exactly one repository selection."""
    original_select = DataRepository.select
    selected_filters: list[Filters] = []

    def select_once(repository: DataRepository, filters: Filters) -> pd.DataFrame:
        """Record the query and delegate to the repository implementation."""
        selected_filters.append(filters)
        return original_select(repository, filters)

    monkeypatch.setattr(DataRepository, "select", select_once)
    shown = page.show_time(
        {"min_magnitude": 2.5, "region": "United States only"}
    )
    assert len(selected_filters) == 1
    assert len(shown["magnitude_figure"].data[0].x) + len(
        shown["magnitude_figure"].data[1].x
    ) == 4
    assert len(shown["energy_figure"].data[0].x) == 4


def test_no_matching_events_show_only_empty_message(page: ModuleType) -> None:
    """The empty-state message replaces the cards and charts for no matches."""
    shown = page.show_time({"min_magnitude": 7})
    assert shown["hidden"] is True
    assert "No events match" in str(shown["message"])
    for key in (
        "cards",
        "daily_legend",
        "daily_figure",
        "magnitude_figure",
        "energy_heading",
        "energy_note",
        "energy_figure",
    ):
        assert shown[key] is no_update


@pytest.fixture
def page(app: Dash) -> ModuleType:
    """Return the Time page. Dash imports it under this name when it creates the app."""
    return sys.modules["pages.time_view"]
