"""Tests for the layout and callbacks of the Statistics page."""

import sys
from types import ModuleType

import pandas as pd
import pytest
from dash import Dash

from quakes.data.repository import DataRepository, set_repository


def test_layout(page: ModuleType) -> None:
    """The page contains four summary cards, two charts and both tables."""
    text = str(page.layout)
    for component in (
        "statistics-cards",
        "magnitude-chart",
        "depth-chart",
        "statistics-summary",
        "statistics-strongest",
        "statistics-content",
        "statistics-empty",
    ):
        assert component in text
    assert text.count("responsive=True") == 2
    assert "className='statistics-cards'" in text
    assert "className='statistics-columns'" in text
    assert "className='statistics-tables'" in text


def test_default_statistics(page: ModuleType) -> None:
    """The default filters show six events and both mockup distribution panels."""
    shown = page.show_statistics(None)
    assert shown["hidden"] is False
    assert shown["message"] is None
    assert [card.children[0].children for card in shown["cards"]] == [
        "Events",
        "Median magnitude",
        "Strongest event",
        "Median depth",
    ]
    assert shown["cards"][0].children[1].children == "6"
    assert shown["cards"][1].children[1].children == "4.8"
    assert "50% are below magnitude 5" in str(shown["cards"][1])
    assert "Kermadec Islands region" in str(shown["cards"][2])
    assert shown["magnitude_heading"] == "Strong quakes are rare"
    assert len(shown["magnitude_figure"].data[0].x) == 4
    assert len(shown["depth_figure"].data[0].x) == 21
    assert "Depth (km)" in str(shown["summary"])
    assert "Strongest events" in str(shown["strongest"])


def test_minimum_magnitude_minus_three_includes_negative_events(
    page: ModuleType, events: pd.DataFrame
) -> None:
    """The lowest slider setting keeps negative magnitudes in the chart."""
    adjusted = events.copy()
    adjusted.loc[adjusted["id"] == "e12", "mag"] = -3.0
    set_repository(DataRepository(adjusted))
    shown = page.show_statistics({"min_magnitude": -3})
    assert shown["cards"][0].children[1].children == "12"
    assert "−3.0 and above" in str(shown["cards"][0])
    assert "−3.0–−2.6" in list(shown["magnitude_figure"].data[0].x)


def test_filtered_statistics_use_the_same_selection(page: ModuleType) -> None:
    """Filtering to North America changes all counts, distributions and strongest rows."""
    shown = page.show_statistics({"min_magnitude": 2.5, "region": "North America"})
    assert shown["cards"][0].children[1].children == "6"
    assert shown["magnitude_figure"].data[0].x == (
        "2.5–2.9",
        "3.0–3.4",
        "3.5–3.9",
        "4.0–4.4",
        "4.5–4.9",
        "5.0–5.4",
        "5.5–5.9",
        "6.0–6.4",
    )
    assert shown["magnitude_figure"].data[0].y == (
        2,
        1,
        None,
        None,
        2,
        None,
        None,
        1,
    )
    assert [
        row.children[0].children
        for row in shown["strongest"].children[1].children[1].children
    ] == [
        "80 km W of Tofino, Canada",
        "12 km S of Volcano, Hawaii",
        "60 km W of Adak, Alaska",
        "5 km N of Reno, Nevada",
        "9 km W of Delta, B.C., MX",
        "10 km S of Ponce, Puerto Rico",
    ]


def test_display_settings_change_dates_depths_and_charts(page: ModuleType) -> None:
    """Tables and charts follow the chosen local time zone, units and theme."""
    shown = page.show_statistics(
        {"min_magnitude": 4.5, "start_date": "2025-05-03", "end_date": "2025-05-03"},
        {"dark": True, "timezone": "Europe/Prague", "units": "mi"},
    )
    assert shown["cards"][0].children[1].children == "1"
    assert "Depth (mi)" in str(shown["summary"])
    assert "4 May" in str(shown["strongest"])
    assert "25 mi" in str(shown["strongest"])
    assert shown["depth_figure"].layout.xaxis.title.text == "Depth (mi)"
    assert shown["depth_figure"].data[0].x[0] == pytest.approx(23.3014125)
    assert shown["depth_figure"].data[0].marker.color == "#7fb0ea"


def test_empty_selection_shows_project_message(page: ModuleType) -> None:
    """An empty selection hides every statistic and displays the shared empty state."""
    shown = page.show_statistics({"min_magnitude": 7})
    assert shown["hidden"] is True
    assert "No events match" in str(shown["message"])


def test_missing_depth_values_are_safe(page: ModuleType, events: pd.DataFrame) -> None:
    """A missing depth does not break distributions or render as a fake number."""
    adjusted = events.copy()
    adjusted.loc[adjusted["id"] == "e06", "depth_km"] = float("nan")
    set_repository(DataRepository(adjusted))
    shown = page.show_statistics({"min_magnitude": -3})
    assert shown["hidden"] is False
    assert len(shown["depth_figure"].data[0].x) == 21
    assert "nan" not in str(shown["strongest"])


def test_strongest_events_are_ordered_by_magnitude_and_time(page: ModuleType) -> None:
    """The strongest table keeps the shared helper's descending, stable ordering."""
    shown = page.show_statistics({"min_magnitude": -3})
    rows = shown["strongest"].children[1].children[1].children
    assert [row.children[0].children for row in rows[:3]] == [
        "Kermadec Islands region",
        "80 km W of Tofino, Canada",
        "south of the Fiji Islands",
    ]


@pytest.fixture
def page(app: Dash) -> ModuleType:
    """Return the Statistics page. Dash imports it under this name when it creates the app."""
    return sys.modules["pages.statistics"]
