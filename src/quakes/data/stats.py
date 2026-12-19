"""Statistics of a table of events. Every function accepts an empty table."""

from datetime import date

import pandas as pd


def summary(events: pd.DataFrame) -> pd.DataFrame:
    """Return count, mean, deviation and quartiles of magnitude and depth."""
    return events[["mag", "depth_km"]].describe()


def daily_counts(
    events: pd.DataFrame, start: date | None = None, end: date | None = None
) -> pd.Series:
    """Return the number of events per UTC day, with 0 for days without events.

    The range defaults to the days of the first and last event. Pass the filter
    dates to also count quiet days before and after them.
    """
    days = events["time_utc"].dt.normalize()
    counts = days.value_counts()
    if events.empty and (start is None or end is None):
        return counts.sort_index()
    first = days.min() if start is None else pd.Timestamp(start).tz_localize("UTC")
    last = days.max() if end is None else pd.Timestamp(end).tz_localize("UTC")
    all_days = pd.date_range(first, last, freq="D", name="time_utc")
    return counts.reindex(all_days, fill_value=0)


def cumulative_energy(events: pd.DataFrame) -> pd.DataFrame:
    """Return each event's energy in joules and the share released up to it (0 to 1)."""
    ordered = events.sort_values("time_utc", ignore_index=True)
    energy = 10 ** (1.5 * ordered["mag"] + 4.8)
    return pd.DataFrame(
        {
            "time_utc": ordered["time_utc"],
            "energy_j": energy,
            "share": energy.cumsum() / energy.sum(),
        }
    )


def top_regions(events: pd.DataFrame, n: int = 6) -> pd.Series:
    """Return the n regions with the most events, largest first."""
    return events["region"].value_counts().head(n)


def strongest_event(events: pd.DataFrame) -> pd.Series | None:
    """Return the event with the largest magnitude, the earliest if several tie."""
    if events.empty:
        return None
    ordered = events.sort_values("time_utc", ignore_index=True)
    return ordered.loc[ordered["mag"].idxmax()]
