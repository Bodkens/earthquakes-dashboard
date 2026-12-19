"""Plotly figures."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from quakes.data.filters import NORTH_AMERICA, UNITED_STATES, WORLD

# Label, upper limit in km (not included) and color of each depth band.
DEPTH_BANDS = (
    ("under 70 km", 70, "#82a9de"),
    ("70–300 km", 300, "#3b73c4"),
    ("300 km and deeper", float("inf"), "#14356f"),
)
HIGHLIGHT_COLOR = "#1a1a22"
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


def depth_colors(depth_km: pd.Series) -> np.ndarray:
    """Return the color of the depth band of every event."""
    limits = [limit for _, limit, _ in DEPTH_BANDS[:-1]]
    colors = np.array([color for _, _, color in DEPTH_BANDS])
    return colors[np.searchsorted(limits, depth_km, side="right")]


def highlight_trace(event: pd.Series | None) -> go.Scattermap:
    """Return the dark dot that lies beneath the selected event."""
    if event is None:
        return go.Scattermap(lat=[], lon=[], hoverinfo="skip")
    return go.Scattermap(
        lat=[event["latitude"]],
        lon=[event["longitude"]],
        mode="markers",
        marker={
            "size": float(dot_size(event["mag"])) + HIGHLIGHT_EXTRA_SIZE,
            "color": HIGHLIGHT_COLOR,
        },
        hoverinfo="skip",
    )


def map_figure(events: pd.DataFrame, region: str, selected: pd.Series | None = None) -> go.Figure:
    """Return a map of the events: trace 0 is the highlight, trace 1 the events."""
    # Small dots are drawn last, so that large ones do not cover them.
    ordered = events.sort_values("mag", ascending=False)
    times = ordered["time_utc"].dt
    hover = (
        ordered["place"]
        + "<br>"
        + times.day.astype(str)
        + times.strftime(" %B %Y, %H:%M UTC")
        + "<br>Magnitude "
        + ordered["mag"].map("{:.1f}".format)
        + ", depth "
        + ordered["depth_km"].map("{:.1f} km".format)
    )
    dots = go.Scattermap(
        lat=ordered["latitude"],
        lon=ordered["longitude"],
        mode="markers",
        marker={
            "size": dot_size(ordered["mag"]),
            "color": depth_colors(ordered["depth_km"]),
            "opacity": 0.85,
        },
        customdata=ordered["id"],
        text=hover,
        hovertemplate="%{text}<extra></extra>",
    )
    figure = go.Figure([highlight_trace(selected), dots])
    figure.update_layout(
        map={"style": "carto-positron", **VIEWS[region]},
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        showlegend=False,
        # Keeps the user's pan and zoom until the region changes.
        uirevision=region,
    )
    return figure
