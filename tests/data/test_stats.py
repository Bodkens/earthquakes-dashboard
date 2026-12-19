"""Tests for the statistics."""

from datetime import date

import pandas as pd
import pytest

from quakes.data.stats import (
    cumulative_energy,
    daily_counts,
    strongest_event,
    summary,
    top_regions,
)


def test_summary(events: pd.DataFrame) -> None:
    """The summary covers magnitude and depth."""
    result = summary(events)
    assert result.loc["count", "mag"] == 12
    assert result.loc["max", "mag"] == 6.0
    assert result.loc["50%", "depth_km"] == 16.0


def test_daily_counts_fill_gaps(events: pd.DataFrame) -> None:
    """Days without events between the first and last event count as 0."""
    assert daily_counts(events).tolist() == [2, 4, 2, 0, 0, 4]


def test_daily_counts_cover_given_range(events: pd.DataFrame) -> None:
    """Quiet days at both ends of the given range are included."""
    counts = daily_counts(events, date(2025, 4, 30), date(2025, 5, 7))
    assert counts.tolist() == [0, 2, 4, 2, 0, 0, 4, 0]
    assert counts.index[0] == pd.Timestamp("2025-04-30", tz="UTC")


def test_cumulative_energy(events: pd.DataFrame) -> None:
    """Energy follows the formula and the share grows to 1, whatever the row order."""
    result = cumulative_energy(events.iloc[::-1])
    assert result["time_utc"].is_monotonic_increasing
    assert result["share"].is_monotonic_increasing
    assert result["share"].iloc[-1] == pytest.approx(1)
    assert result["energy_j"].max() == pytest.approx(10**13.8)


def test_top_regions(events: pd.DataFrame) -> None:
    """Regions are ordered by their number of events and limited to n."""
    result = top_regions(events, 2)
    assert result.to_dict() == {"Nevada": 2, "Japan": 2}


def test_strongest_event_prefers_earliest(events: pd.DataFrame) -> None:
    """Of two events with the same magnitude, the earlier one is returned."""
    event = strongest_event(events.iloc[::-1])
    assert event is not None
    assert event["id"] == "e06"


def test_empty_selection(events: pd.DataFrame) -> None:
    """No statistic fails when there are no events."""
    empty = events.iloc[:0]
    assert summary(empty).loc["count", "mag"] == 0
    assert daily_counts(empty).empty
    assert daily_counts(empty, date(2025, 5, 1), date(2025, 5, 3)).tolist() == [0, 0, 0]
    assert cumulative_energy(empty).empty
    assert top_regions(empty).empty
    assert strongest_event(empty) is None
