"""Tests for the callbacks of the Map page."""

import sys
from collections.abc import Callable
from contextlib import AbstractContextManager
from types import ModuleType

import pytest
from dash import Dash, no_update
from dash.exceptions import PreventUpdate


@pytest.fixture
def page(app: Dash) -> ModuleType:
    """Return the Map page. Dash imports it under this name when it creates the app."""
    return sys.modules["pages.earthquakes"]


def test_default_events(page: ModuleType) -> None:
    """The default filters show 6 events and select the earlier of the two strongest."""
    shown = page.show_events(None)
    highlight, dots = shown["figure"].data
    assert len(dots.lat) == 6
    assert highlight.lat == (-30.0,)
    assert "Kermadec Islands region" in str(shown["event"])
    assert "Kermadec Islands" in str(shown["regions"])
    assert (shown["heading"], shown["hidden"]) == ("Earthquakes worldwide", False)
    assert shown["message"] is None


def test_filters_change_everything(page: ModuleType) -> None:
    """New filters change the map and the cards, and forget the last click."""
    shown = page.show_events({"min_magnitude": 2, "region": "United States only"})
    assert len(shown["figure"].data[1].lat) == 5
    assert shown["figure"].layout.uirevision == "United States only"
    assert shown["heading"] == "Earthquakes: United States only"
    assert "Volcano, Hawaii" in str(shown["event"])
    assert "Japan" not in str(shown["regions"])
    assert shown["click"] is None


def test_no_events(page: ModuleType) -> None:
    """The message replaces the content, and the hidden map is not drawn again."""
    shown = page.show_events({"min_magnitude": 7})
    assert shown["hidden"] is True
    assert "No events match" in str(shown["message"])
    assert shown["figure"] is no_update


def test_click_selects_event(page: ModuleType) -> None:
    """A click fills the card and changes only the highlight on the map."""
    card, figure = page.select_event({"points": [{"customdata": "e09"}]})
    assert "south of the Fiji Islands" in str(card)
    (operation,) = figure.to_plotly_json()["operations"]
    assert operation["location"] == ["data", 0]
    assert operation["params"]["value"].lat == (-24.0,)


def test_display_settings(page: ModuleType) -> None:
    """The map, legend and card all follow the display settings."""
    store = {"dark": True, "timezone": "Europe/Prague", "units": "mi"}
    shown = page.show_events(None, store)
    assert shown["figure"].layout.map.style == "carto-darkmatter"
    assert "43–186 mi" in str(shown["legend"])
    assert "Time (Prague)" in str(shown["event"])
    card, _ = page.select_event({"points": [{"customdata": "e09"}]}, store)
    assert "Time (Prague)" in str(card)


def test_clicked_event_survives_display_change(
    page: ModuleType, triggered: Callable[..., AbstractContextManager[None]]
) -> None:
    """A new theme keeps the clicked event, but new filters select the strongest one."""
    click = {"points": [{"customdata": "e09"}]}
    with triggered("display.data"):
        shown = page.show_events(None, {"dark": True}, click)
    assert "south of the Fiji Islands" in str(shown["event"])
    assert shown["figure"].data[0].lat == (-24.0,)
    assert shown["click"] is no_update
    with triggered("filters.data", "display.data"):
        shown = page.show_events(None, {"dark": True}, click)
    assert "Kermadec Islands region" in str(shown["event"])
    assert shown["click"] is None


@pytest.mark.parametrize("click", [None, {"points": [{"customdata": "unknown"}]}])
def test_click_without_event(page: ModuleType, click: dict | None) -> None:
    """A cleared click or an unknown id changes nothing."""
    with pytest.raises(PreventUpdate):
        page.select_event(click)
