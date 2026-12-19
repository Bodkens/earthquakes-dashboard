"""Check against the full dataset. Skipped when it has not been downloaded."""

import pandas as pd
import pytest

from quakes.components.filter_bar import MAGNITUDE_MIN
from quakes.data.filters import NORTH_AMERICA, UNITED_STATES, Filters
from quakes.data.loader import CACHE_DIR, CACHE_NAME, read_events
from quakes.data.repository import DataRepository
from quakes.data.stats import cumulative_energy, daily_counts, strongest_event, top_regions

FULL_CSV = CACHE_DIR / CACHE_NAME

pytestmark = pytest.mark.skipif(not FULL_CSV.exists(), reason="full dataset not downloaded")


@pytest.fixture(scope="module")
def full_events() -> pd.DataFrame:
    """Return the clean table of the full dataset."""
    return read_events(FULL_CSV)


def test_event_counts(full_events: pd.DataFrame) -> None:
    """The areas contain the expected number of events."""
    repo = DataRepository(full_events)
    assert len(full_events) == 20_000
    assert len(repo.select(Filters())) == 1_005
    assert len(repo.select(Filters(min_magnitude=MAGNITUDE_MIN))) == 20_000
    assert len(repo.select(Filters(min_magnitude=2.5, region=NORTH_AMERICA))) == 1_624
    assert len(repo.select(Filters(min_magnitude=2.5, region=UNITED_STATES))) == 1_505


def test_statistics_match_mockups(full_events: pd.DataFrame) -> None:
    """The default selection gives the values shown in docs/design/."""
    selected = DataRepository(full_events).select(Filters())
    regions = {
        "Indonesia": 95,
        "Argentina": 90,
        "Papua New Guinea": 86,
        "Japan": 71,
        "Tonga": 55,
        "Philippines": 40,
    }
    assert list(top_regions(selected).items()) == list(regions.items())
    days = daily_counts(selected)
    assert len(days) == 62
    assert days.max() == 55
    assert days.idxmax() == pd.Timestamp("2025-05-02", tz="UTC")
    event = strongest_event(selected)
    assert event is not None
    assert event["mag"] == 7.4
    energy = cumulative_energy(selected)["energy_j"]
    assert energy.max() / energy.sum() == pytest.approx(0.55, abs=0.005)
