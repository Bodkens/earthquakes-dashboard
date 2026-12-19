"""Fixtures shared by all tests."""

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from pathlib import Path

import pandas as pd
import pytest
from dash import Dash
from dash._callback_context import context_value
from dash._utils import AttributeDict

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


@pytest.fixture
def triggered() -> Callable[..., AbstractContextManager[None]]:
    """Return a context in which a callback runs because of the given properties."""

    @contextmanager
    def context(*properties: str) -> Iterator[None]:
        """Set the callback context, such as for "display.data", and restore it afterwards."""
        inputs = [{"prop_id": name, "value": None} for name in properties]
        token = context_value.set(AttributeDict(triggered_inputs=inputs))
        try:
            yield
        finally:
            context_value.reset(token)

    return context
