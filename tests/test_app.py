"""Tests for starting the app, the page frame and the shared filters."""

from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Any

import pandas as pd
import pytest
from dash import Dash

from quakes import app as app_module
from quakes.data import repository
from quakes.data.filters import Filters
from quakes.data.loader import DataUnavailableError


def test_data_is_loaded_before_dash(
    events: pd.DataFrame, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The repository is ready when the Dash app is created, and the app responds."""
    monkeypatch.setattr(repository, "_repository", None)
    monkeypatch.setattr(app_module, "load_events", lambda: events)
    loaded: list[int] = []

    def create_dash(*args: object, **kwargs: object) -> Dash:
        """Record the number of loaded events, then create the real app."""
        loaded.append(len(repository.get_repository().select(Filters(min_magnitude=0))))
        return Dash(*args, **kwargs)

    monkeypatch.setattr(app_module, "Dash", create_dash)
    app = app_module.create_app()
    assert loaded == [12]
    assert app.server.test_client().get("/").status_code == 200


def test_main_exits_with_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing data ends the program with the error message."""

    def fail() -> pd.DataFrame:
        """Stand in for a load without network or cache."""
        raise DataUnavailableError("no data")

    monkeypatch.setattr(app_module, "load_events", fail)
    with pytest.raises(SystemExit, match="no data"):
        app_module.main()


def count(**changes: Any) -> str:
    """Return the number shown in the filter bar after changing some default filters."""
    start, end, magnitude, region = app_module.reset_filters(1)
    values = {"start_date": start, "end_date": end, "min_magnitude": magnitude, "region": region}
    store = app_module.store_filters(**(values | changes))
    return app_module.count_events(store)[0].children


def test_every_app_has_its_callbacks(app: Dash) -> None:
    """A second app gets the same callbacks as the first one."""
    second = app_module.create_app()
    assert app.callback_map
    assert second.callback_map.keys() == app.callback_map.keys()


@pytest.mark.parametrize(
    ("path", "title", "active", "hidden"),
    [
        ("/", "Event locations on the map", 0, False),
        ("/statistics", "Dataset statistics", 1, False),
        ("/time/", "Progression in time", 2, False),
        ("/settings", "Settings", 3, True),
    ],
)
def test_show_page(app: Dash, path: str, title: str, active: int, hidden: bool) -> None:
    """Each page has its title and link, and only Settings hides the filter bar."""
    links, shown_title, bar_hidden = app_module.show_page(path)
    assert (shown_title, bar_hidden) == (title, hidden)
    assert [i for i, link in enumerate(links) if "active" in link.className] == [active]


def test_show_unknown_page(app: Dash) -> None:
    """An unknown address has no active link and no filter bar."""
    links, title, hidden = app_module.show_page("/nothing")
    assert (title, hidden) == ("Page not found", True)
    assert not any("active" in link.className for link in links)


def test_reset(app: Dash) -> None:
    """Reset gives the full date range, magnitude 4.5 and World."""
    assert app_module.reset_filters(1) == ("2025-05-01", "2025-05-06", 4.5, "World")


def test_event_count(app: Dash) -> None:
    """The count follows the filters, also when a date is cleared or nothing matches."""
    assert count() == "6"
    assert count(min_magnitude=0, region="North America") == "8"
    assert count(min_magnitude=-3) == "12"
    assert count(min_magnitude=-3, start_date=None, end_date="2025-05-01") == "2"
    assert count(start_date="2025-05-06", end_date="2025-05-01") == "0"
    assert app_module.count_events(None)[0].children == "6"


def test_slider_value_is_rounded(app: Dash) -> None:
    """Float noise in the slider value does not leave out events of that magnitude."""
    assert count(min_magnitude=2.4000000000000004) == count(min_magnitude=2.4) == "11"


def test_magnitude_label(triggered: Callable[..., AbstractContextManager[None]]) -> None:
    """The label follows the handle while it moves, and the value after Reset."""

    def label(changed: str) -> str:
        """Return the label after one property of the slider has changed."""
        with triggered(f"filter-magnitude.{changed}"):
            return app_module.show_magnitude(-1.2, 4.5)

    assert label("drag_value") == "−1.2"
    assert label("value") == "4.5"


def test_theme_script_comes_first(app: Dash) -> None:
    """The theme is set before the page is drawn, by a script that is loaded only once."""
    client = app.server.test_client()
    page = client.get("/").text
    assert page.count("theme.js") == 1
    assert page.index("theme.js") < page.index("</head>")
    assert client.get("/assets/theme.js").status_code == 200


def test_settings_are_kept_in_the_browser(app: Dash) -> None:
    """Only the settings are saved in local storage, with the defaults at first."""
    stores = {
        part.id: part for part in app.layout.children if getattr(part, "_type", "") == "Store"
    }
    assert stores["settings"].storage_type == "local"
    assert stores["settings"].data == {"theme": "system", "timezone": "utc", "units": "km"}
    assert not hasattr(stores["filters"], "storage_type")
