"""In-memory store of all events, shared by the pages."""

from datetime import date

import pandas as pd

from quakes.data.filters import Filters, region_mask


class DataRepository:
    """Holds the table of all events and hands out copies of parts of it."""

    def __init__(self, events: pd.DataFrame) -> None:
        """Store the clean table returned by load_events()."""
        self._events = events

    def select(self, filters: Filters) -> pd.DataFrame:
        """Return the events that match every filter, as a new table."""
        events = self._events
        mask = (events["mag"] >= filters.min_magnitude) & self._in_area(filters.region)
        if filters.start_date is not None:
            mask &= events["time_utc"] >= _midnight(filters.start_date)
        if filters.end_date is not None:
            next_day = _midnight(filters.end_date) + pd.Timedelta(days=1)
            mask &= events["time_utc"] < next_day
        return events[mask].reset_index(drop=True)

    def date_range(self) -> tuple[date, date]:
        """Return the UTC days of the first and last event."""
        times = self._events["time_utc"]
        return times.min().date(), times.max().date()

    def get_event(self, event_id: str) -> pd.Series | None:
        """Return one event, or None if the id is unknown."""
        matches = self._events[self._events["id"] == event_id]
        return None if matches.empty else matches.iloc[0].copy()

    def _in_area(self, region: str) -> pd.Series:
        """Return a coordinate mask for the selected geographic region."""
        events = self._events
        return region_mask(events["longitude"], events["latitude"], region)


_repository: DataRepository | None = None


def set_repository(repository: DataRepository) -> None:
    """Set the repository shared by all pages."""
    global _repository
    _repository = repository


def get_repository() -> DataRepository:
    """Return the repository shared by all pages."""
    if _repository is None:
        raise RuntimeError("The data is not loaded yet. Call create_app() first.")
    return _repository


def _midnight(day: date) -> pd.Timestamp:
    """Return the start of a day in UTC."""
    return pd.Timestamp(day).tz_localize("UTC")
