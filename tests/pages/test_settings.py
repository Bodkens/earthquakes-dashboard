"""Tests for the layout and callbacks of the Settings page."""

import sys
from collections.abc import Callable
from contextlib import AbstractContextManager
from types import ModuleType

import pandas as pd
import pytest
from dash import Dash, no_update

from quakes.data.repository import DataRepository, set_repository

DEFAULTS = {"theme": "system", "timezone": "utc", "units": "km"}
SAVED = {"theme": "dark", "timezone": "local", "units": "mi"}


@pytest.fixture
def page(app: Dash) -> ModuleType:
    """Return the Settings page. Dash imports it under this name when it creates the app."""
    return sys.modules["pages.settings"]


def test_layout(page: ModuleType) -> None:
    """The page has every option, and the examples use the default filters."""
    text = str(page.layout())
    for value in ("System", "Light", "Dark", "UTC", "My local time", "Kilometers", "Miles"):
        assert f"children='{value}'" in text
    assert "Reset to defaults" in text
    assert "Deepest event: 500 km" in text
    assert "Deepest event: 311 mi" in text


def test_opening_the_page_shows_saved_settings(page: ModuleType) -> None:
    """Unselected options are filled from the store and never overwrite it."""
    assert page.sync_settings(None, None, None, None, SAVED) == (no_update, "dark", "local", "mi")
    assert page.sync_settings(None, None, None, None, None) == (no_update, "system", "utc", "km")


def test_change_is_saved(
    page: ModuleType, triggered: Callable[..., AbstractContextManager[None]]
) -> None:
    """Choosing an option saves it with the others, and does not select any option again."""
    with triggered("setting-theme.value"):
        saved, *options = page.sync_settings(None, "dark", "utc", "km", DEFAULTS)
    assert saved == {**DEFAULTS, "theme": "dark"}
    assert all(option is no_update for option in options)


def test_reset(page: ModuleType, triggered: Callable[..., AbstractContextManager[None]]) -> None:
    """Reset saves and shows the defaults."""
    with triggered("settings-reset.n_clicks"):
        result = page.sync_settings(1, "dark", "local", "mi", SAVED)
    assert result == (DEFAULTS, "system", "utc", "km")


@pytest.mark.parametrize(
    ("store", "example"),
    [
        ({"local_timezone": "Europe/Prague"}, "2 May 2025, 10:00 in Prague"),
        ({"local_timezone": "Mars/Base"}, "2 May 2025, 08:00"),
        (None, "2 May 2025, 08:00"),
    ],
)
def test_timezone_examples(page: ModuleType, store: dict[str, str] | None, example: str) -> None:
    """Both options show the same moment, the second one in the browser's time zone."""
    utc, local = page.timezone_options(store)
    assert "children='2 May 2025, 08:00'" in str(utc)
    assert f"children='{example}'" in str(local)


def test_page_without_events(page: ModuleType, events: pd.DataFrame) -> None:
    """Without events the page still works, only without examples."""
    set_repository(DataRepository(events.iloc[:0]))
    text = str(page.layout())
    assert "My local time" in text
    assert "Deepest event" not in text
