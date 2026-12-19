"""Fixtures shared by all tests."""

from pathlib import Path

import pandas as pd
import pytest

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
