"""Tests for the statistics."""

from datetime import date

import pandas as pd
import pytest

from quakes.data.stats import (
    cumulative_energy,
    daily_counts,
    depth_counts,
    magnitude_counts,
    rolling_average,
    strongest_event,
    strongest_events,
    summary,
    top_regions,
)


def test_summary(events: pd.DataFrame) -> None:
    """The summary covers magnitude and depth."""
    result = summary(events)
    assert result.loc["count", "mag"] == 12
    assert result.loc["max", "mag"] == 6.0
    assert result.loc["50%", "depth_km"] == 16.0


def test_magnitude_counts_include_boundaries_and_gaps() -> None:
    """Magnitude bins start on 0.5 boundaries and fill gaps between events."""
    table = pd.DataFrame({"mag": [-1.0, -0.5, 0.5, 1.0]})
    counts = magnitude_counts(table)
    assert counts.index.tolist() == [-1.0, -0.5, 0.0, 0.5, 1.0]
    assert counts.tolist() == [1, 1, 0, 1, 1]


def test_depth_counts_include_boundaries_and_negative_values() -> None:
    """Depth bins floor negative values and include exact lower limits."""
    table = pd.DataFrame({"depth_km": [-25.1, -25.0, 0.0, 24.9, 25.0, 75.0]})
    counts = depth_counts(table)
    assert counts.index.tolist() == [-50, -25, 0, 25, 50, 75]
    assert counts.tolist() == [1, 1, 2, 1, 0, 1]


def test_daily_counts_fill_gaps(events: pd.DataFrame) -> None:
    """Days without events between the first and last event count as 0."""
    assert daily_counts(events).tolist() == [2, 4, 2, 0, 0, 4]


def test_daily_counts_cover_given_range(events: pd.DataFrame) -> None:
    """Quiet days at both ends of the given range are included."""
    counts = daily_counts(events, date(2025, 4, 30), date(2025, 5, 7))
    assert counts.tolist() == [0, 2, 4, 2, 0, 0, 4, 0]
    assert counts.index[0] == pd.Timestamp("2025-04-30", tz="UTC")


def test_rolling_average_defaults_to_seven_days() -> None:
    """The first full seven-day average appears on the seventh day."""
    counts = pd.Series(
        range(1, 10),
        index=pd.date_range("2025-05-01", periods=9, tz="UTC", name="time_utc"),
    )
    result = rolling_average(counts)
    assert result.iloc[:6].isna().all()
    assert result.iloc[6:].tolist() == [4.0, 5.0, 6.0]
    assert result.index.equals(counts.index)


def test_rolling_average_custom_window() -> None:
    """A custom window averages only the requested trailing days."""
    counts = pd.Series([2, 4, 6, 8])
    result = rolling_average(counts, days=3)
    assert result.iloc[:2].isna().all()
    assert result.iloc[2:].tolist() == [4.0, 6.0]


def test_rolling_average_empty_input_preserves_index() -> None:
    """An empty series stays empty and keeps its date index."""
    index = pd.DatetimeIndex([], tz="UTC", name="time_utc")
    counts = pd.Series([], index=index, dtype="int64", name="count")
    result = rolling_average(counts)
    assert result.empty
    assert result.index.equals(index)


def test_rolling_average_shorter_than_window() -> None:
    """A range shorter than the window has no complete averages."""
    counts = pd.Series([1, 3, 5], index=pd.date_range("2025-05-01", periods=3, tz="UTC"))
    result = rolling_average(counts)
    assert result.isna().all()
    assert result.index.equals(counts.index)


def test_rolling_average_includes_zero_count_days() -> None:
    """Zero-count days contribute to each complete window."""
    counts = pd.Series([0, 0, 3, 0])
    result = rolling_average(counts, days=3)
    assert result.iloc[:2].isna().all()
    assert result.iloc[2:].tolist() == [1.0, 1.0]


@pytest.mark.parametrize("days", [0, -1])
def test_rolling_average_requires_positive_integer_window(days: int) -> None:
    """A rolling window must be a positive integer."""
    with pytest.raises(ValueError, match="days must be a positive integer"):
        rolling_average(pd.Series([1, 2]), days)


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


def test_strongest_events_order_ties_and_limit() -> None:
    """Strongest events sort by magnitude, then time, and respect the requested limit."""
    table = pd.DataFrame(
        {
            "id": [
                "later",
                "earlier",
                "six-five",
                "six",
                "five-five",
                "five",
                "four-five",
                "four",
            ],
            "mag": [7.0, 7.0, 6.5, 6.0, 5.5, 5.0, 4.5, 4.0],
            "time_utc": pd.to_datetime(
                [
                    "2025-05-02",
                    "2025-05-01",
                    "2025-05-03",
                    "2025-05-04",
                    "2025-05-05",
                    "2025-05-06",
                    "2025-05-07",
                    "2025-05-08",
                ],
                utc=True,
            ),
        }
    )
    assert strongest_events(table)["id"].tolist() == [
        "earlier",
        "later",
        "six-five",
        "six",
        "five-five",
        "five",
        "four-five",
    ]


def test_strongest_events_returns_fewer_than_seven(events: pd.DataFrame) -> None:
    """A selection smaller than the default limit is returned in strongest-first order."""
    result = strongest_events(events.iloc[:3])
    assert len(result) == 3
    assert result["mag"].is_monotonic_decreasing


def test_empty_selection(events: pd.DataFrame) -> None:
    """No statistic fails when there are no events."""
    empty = events.iloc[:0]
    assert summary(empty).loc["count", "mag"] == 0
    assert magnitude_counts(empty).empty
    assert depth_counts(empty).empty
    assert daily_counts(empty).empty
    assert daily_counts(empty, date(2025, 5, 1), date(2025, 5, 3)).tolist() == [0, 0, 0]
    assert cumulative_energy(empty).empty
    assert top_regions(empty).empty
    assert strongest_event(empty) is None
    assert strongest_events(empty).empty
