"""Plotly figures."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from quakes.components.display import Display, convert_depth, format_depth, format_times
from quakes.data.filters import NORTH_AMERICA, UNITED_STATES, WORLD

# Depths in km at which the second and third band start.
DEPTH_LIMITS = (70, 300)
# Colors of the bands, shallow to deep. Deep events stand out most from the map.
LIGHT_DEPTH_COLORS = ("#82a9de", "#3b73c4", "#14356f")
DARK_DEPTH_COLORS = ("#3f6fb0", "#7fb0ea", "#d6e7fb")
LIGHT_HIGHLIGHT = "#1a1a22"
DARK_HIGHLIGHT = "#f2f1ec"
HIGHLIGHT_EXTRA_SIZE = 8

# Fixed views, because an average of longitudes fails for areas that cross longitude 180.
VIEWS = {
    WORLD: {"center": {"lat": 15, "lon": 150}, "zoom": 1.15},
    NORTH_AMERICA: {"center": {"lat": 48, "lon": -110}, "zoom": 2.2},
    UNITED_STATES: {"center": {"lat": 48, "lon": -120}, "zoom": 2.5},
}


def dot_size(magnitude: float | pd.Series) -> np.ndarray:
    """Return dot diameters in pixels, between 5 for magnitude 2.5 and 30 for 7."""
    return np.interp(magnitude, [2.5, 4.5, 5, 6, 7], [5, 8, 12, 20, 30])


def depth_palette(display: Display) -> tuple[str, ...]:
    """Return the colors of the depth bands in the current theme, shallow to deep."""
    return DARK_DEPTH_COLORS if display.dark else LIGHT_DEPTH_COLORS


def depth_labels(display: Display) -> tuple[str, ...]:
    """Return the names of the depth bands in the chosen units, shallow to deep."""
    first, second = (f"{convert_depth(limit, display):.0f}" for limit in DEPTH_LIMITS)
    unit = display.units
    return f"under {first} {unit}", f"{first}–{second} {unit}", f"{second} {unit} and deeper"


def depth_colors(depth_km: pd.Series, display: Display = Display()) -> np.ndarray:
    """Return the color of the depth band of every event."""
    colors = np.array(depth_palette(display))
    return colors[np.searchsorted(DEPTH_LIMITS, depth_km, side="right")]


def highlight_trace(event: pd.Series | None, display: Display = Display()) -> go.Scattermap:
    """Return the dot that lies beneath the selected event and contrasts with the map."""
    if event is None:
        return go.Scattermap(lat=[], lon=[], hoverinfo="skip")
    return go.Scattermap(
        lat=[event["latitude"]],
        lon=[event["longitude"]],
        mode="markers",
        marker={
            "size": float(dot_size(event["mag"])) + HIGHLIGHT_EXTRA_SIZE,
            "color": DARK_HIGHLIGHT if display.dark else LIGHT_HIGHLIGHT,
        },
        hoverinfo="skip",
    )


def map_figure(
    events: pd.DataFrame,
    region: str,
    selected: pd.Series | None = None,
    display: Display = Display(),
) -> go.Figure:
    """Return a map of the events: trace 0 is the highlight, trace 1 the events."""
    # Small dots are drawn last, so that large ones do not cover them.
    ordered = events.sort_values("mag", ascending=False)
    hover = (
        ordered["place"]
        + "<br>"
        + format_times(ordered["time_utc"], display)
        + "<br>Magnitude "
        + ordered["mag"].map("{:.1f}".format)
        + ", depth "
        + ordered["depth_km"].map(lambda depth: format_depth(depth, display))
    )
    dots = go.Scattermap(
        lat=ordered["latitude"],
        lon=ordered["longitude"],
        mode="markers",
        marker={
            "size": dot_size(ordered["mag"]),
            "color": depth_colors(ordered["depth_km"], display),
            "opacity": 0.85,
        },
        customdata=ordered["id"],
        text=hover,
        hovertemplate="%{text}<extra></extra>",
    )
    figure = go.Figure([highlight_trace(selected, display), dots])
    figure.update_layout(
        map={
            "style": "carto-darkmatter" if display.dark else "carto-positron",
            **VIEWS[region],
        },
        paper_bgcolor="rgba(0, 0, 0, 0)",
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        showlegend=False,
        # Keeps the user's pan and zoom until the region changes.
        uirevision=region,
    )
    return figure
