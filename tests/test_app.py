"""Tests for starting the app."""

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
