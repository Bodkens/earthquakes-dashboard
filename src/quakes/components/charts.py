"""Plotly figures."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from quakes.components.display import (
    Display,
    convert_depth,
    format_depth,
    format_number,
    format_times,
)
from quakes.data.filters import NORTH_AMERICA, UNITED_STATES, WORLD

# Depths in km at which the second and third band start.
DEPTH_LIMITS = (70, 300)
# Colors of the bands, shallow to deep. Deep events stand out most from the map.
LIGHT_DEPTH_COLORS = ("#82a9de", "#3b73c4", "#14356f")
DARK_DEPTH_COLORS = ("#3f6fb0", "#7fb0ea", "#d6e7fb")
LIGHT_CHART_COLORS = {
    "bar": LIGHT_DEPTH_COLORS[1],
    "highlight": "#c62828",
    "text": "#5c5c66",
    "grid": "#e4e2dc",
}
DARK_CHART_COLORS = {
    "bar": DARK_DEPTH_COLORS[1],
    "highlight": "#f0655f",
    "text": "#a9abb5",
    "grid": "#31343d",
}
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


def magnitude_figure(counts: pd.Series, display: Display = Display()) -> go.Figure:
    """Return magnitude counts in half-magnitude bins on a logarithmic scale."""
    values = [int(count) for count in counts]
    labels = [_magnitude_label(float(lower)) for lower in counts.index]
    colors = _chart_colors(display)
    bar_colors = [
        colors["highlight"] if float(lower) >= 6 else colors["bar"]
        for lower in counts.index
    ]
    visible_values = [count if count > 0 else None for count in values]
    text = [f"{count:,}" if count > 0 else "" for count in values]
    bars = go.Bar(
        x=labels,
        y=visible_values,
        marker={"color": bar_colors},
        text=text,
        textposition="outside",
        textfont={"color": colors["text"]},
        cliponaxis=False,
    )
    return _style_distribution_figure(
        go.Figure(bars), display, "Magnitude", "Events", "log"
    )


def depth_figure(counts: pd.Series, display: Display = Display()) -> go.Figure:
    """Return counts in 25-km depth bins with the axis converted to chosen units."""
    colors = _chart_colors(display)
    bin_width_km = 25
    centers = [
        convert_depth(float(lower) + bin_width_km / 2, display)
        for lower in counts.index
    ]
    bars = go.Bar(
        x=centers,
        y=[int(count) for count in counts],
        width=convert_depth(bin_width_km, display) * 0.9,
        marker={"color": colors["bar"]},
    )
    figure = _style_distribution_figure(
        go.Figure(bars), display, f"Depth ({display.units})", "Events", "linear"
    )
    figure.update_xaxes(tickformat=".0f")
    return figure


def _chart_colors(display: Display) -> dict[str, str]:
    """Return the bar, highlight, text and grid colors for the current theme."""
    return DARK_CHART_COLORS if display.dark else LIGHT_CHART_COLORS


def _magnitude_label(lower: float) -> str:
    """Return a one-decimal label for the half-magnitude interval."""
    upper = lower + 0.4
    return f"{format_number(lower, 1)}–{format_number(upper, 1)}"


def _style_distribution_figure(
    figure: go.Figure,
    display: Display,
    x_title: str,
    y_title: str,
    y_axis_type: str,
) -> go.Figure:
    """Apply shared transparent backgrounds and theme-aware axes to a distribution chart."""
    colors = _chart_colors(display)
    figure.update_layout(
        paper_bgcolor="rgba(0, 0, 0, 0)",
        plot_bgcolor="rgba(0, 0, 0, 0)",
        margin={"l": 58, "r": 18, "t": 28, "b": 52},
        bargap=0.28,
        showlegend=False,
        font={"color": colors["text"]},
        xaxis={
            "title": {"text": x_title},
            "tickfont": {"color": colors["text"]},
            "linecolor": colors["grid"],
            "showgrid": False,
            "zeroline": False,
            "ticks": "outside",
            "tickcolor": colors["grid"],
        },
        yaxis={
            "title": {"text": y_title},
            "type": y_axis_type,
            "tickfont": {"color": colors["text"]},
            "gridcolor": colors["grid"],
            "zerolinecolor": colors["grid"],
            "ticks": "outside",
            "tickcolor": colors["grid"],
            "rangemode": "tozero" if y_axis_type == "linear" else None,
        },
    )
    return figure
