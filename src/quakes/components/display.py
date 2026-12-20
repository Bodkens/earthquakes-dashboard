"""Display settings: theme, time zone and units, and how times and depths are written."""

from dataclasses import dataclass
from typing import Any, Self
from zoneinfo import available_timezones

import pandas as pd

KILOMETERS = "km"
MILES = "mi"
UTC = "UTC"
MILES_PER_KM = 0.621371

DEFAULT_SETTINGS = {"theme": "system", "timezone": "utc", "units": KILOMETERS}
SETTING_VALUES = {
    "theme": ("system", "light", "dark"),
    "timezone": ("utc", "local"),
    "units": (KILOMETERS, MILES),
}

_TIMEZONES = frozenset(available_timezones())


@dataclass(frozen=True)
class Display:
    """How the pages are shown, with the device theme and time zone already resolved."""

    dark: bool = False
    timezone: str = UTC
    units: str = KILOMETERS

    @classmethod
    def from_store(cls, store: Any) -> Self:
        """Build from dcc.Store values, with the default for each missing or invalid one."""
        values = store if isinstance(store, dict) else {}
        units = values.get("units")
        return cls(
            dark=values.get("dark") is True,
            timezone=valid_timezone(values.get("timezone")),
            units=units if units in SETTING_VALUES["units"] else KILOMETERS,
        )

    @property
    def city(self) -> str:
        """Return the city of the time zone, or UTC."""
        return self.timezone.rsplit("/", 1)[-1].replace("_", " ")


def valid_timezone(name: Any) -> str:
    """Return the name of a known time zone, or UTC if it is unknown."""
    return name if isinstance(name, str) and name in _TIMEZONES else UTC


def valid_settings(saved: Any) -> dict[str, str]:
    """Return the saved settings, with the default for each missing or invalid one."""
    values = saved if isinstance(saved, dict) else {}
    return {
        key: values[key] if values.get(key) in SETTING_VALUES[key] else default
        for key, default in DEFAULT_SETTINGS.items()
    }


def format_number(value: float, decimals: int) -> str:
    """Return a number with a real minus sign."""
    return f"{value:.{decimals}f}".replace("-", "−")


def format_time(time: pd.Timestamp, display: Display) -> str:
    """Return a time in the chosen time zone, without the name of the zone."""
    local = time.tz_convert(display.timezone)
    return f"{local.day} {local:%B %Y, %H:%M}"


def format_date(
    time: pd.Timestamp | None, display: Display, include_year: bool = True
) -> str:
    """Return a date in the chosen time zone, optionally including the year."""
    if time is None or pd.isna(time):
        return ""
    local = time.tz_convert(display.timezone)
    year = f" {local.year}" if include_year else ""
    return f"{local.day} {local:%B}{year}"


def format_times(times: pd.Series, display: Display) -> pd.Series:
    """Return a column of times in the chosen time zone, each with the name of the zone."""
    local = times.dt.tz_convert(display.timezone).dt
    zone = UTC if display.city == UTC else f"({display.city})"
    return local.day.astype(str) + local.strftime(" %B %Y, %H:%M ") + zone


def convert_depth(depth_km: float, display: Display) -> float:
    """Return a depth in the chosen units."""
    return depth_km * MILES_PER_KM if display.units == MILES else depth_km


def format_depth(depth_km: float, display: Display, decimals: int = 1) -> str:
    """Return a depth in the chosen units, with the unit."""
    return f"{format_number(convert_depth(depth_km, display), decimals)} {display.units}"
