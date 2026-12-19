"""Fixtures shared by all tests."""

from pathlib import Path

import pandas as pd
import pytest
from dash import Dash

from quakes import app as app_module
from quakes.data import repository
from quakes.data.loader import read_events

EVENTS_CSV = Path(__file__).parent / "data" / "events.csv"


@pytest.fixture
def events_csv() -> Path:
    """Return the path of the small sample dataset."""
    return EVENTS_CSV


@pytest.fixture
def events() -> pd.DataFrame:
    """Return the clean table of the small sample dataset."""
    return read_events(EVENTS_CSV)


@pytest.fixture
def app(events: pd.DataFrame, monkeypatch: pytest.MonkeyPatch) -> Dash:
    """Return the app running on the small sample dataset."""
    monkeypatch.setattr(repository, "_repository", None)
    monkeypatch.setattr(app_module, "load_events", lambda: events)
    return app_module.create_app()
