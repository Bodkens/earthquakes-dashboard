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
from quakes.data.filters import (
    AFRICA,
    ANTARCTICA,
    ASIA,
    EUROPE,
    NORTH_AMERICA,
    OCEANIA,
    SOUTH_AMERICA,
    WORLD,
)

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
    AFRICA: {"center": {"lat": 0, "lon": 20}, "zoom": 1.5},
    ASIA: {"center": {"lat": 35, "lon": 100}, "zoom": 1.15},
    EUROPE: {"center": {"lat": 52, "lon": 15}, "zoom": 2.0},
    NORTH_AMERICA: {"center": {"lat": 45, "lon": -100}, "zoom": 1.3},
    SOUTH_AMERICA: {"center": {"lat": -15, "lon": -60}, "zoom": 1.4},
    OCEANIA: {"center": {"lat": -20, "lon": 150}, "zoom": 1.0},
    ANTARCTICA: {"center": {"lat": -82, "lon": 0}, "zoom": 0.7},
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


def daily_figure(
    counts: pd.Series,
    average: pd.Series,
    strong: pd.DataFrame,
    display: Display = Display(),
) -> go.Figure:
    """Return UTC daily counts, their rolling average and high-magnitude events."""
    colors = _chart_colors(display)
    bars = go.Bar(
        x=counts.index,
        y=counts,
        marker={"color": colors["bar"]},
        hovertemplate="%{x|%d %b %Y}<br>%{y} events<extra></extra>",
    )
    average_line = go.Scatter(
        x=average.index,
        y=average,
        mode="lines",
        line={"color": colors["text"], "width": 2},
        connectgaps=False,
        hovertemplate="%{x|%d %b %Y}<br>%{y:.1f} events<extra></extra>",
    )

    daily_max = float(counts.max()) if not counts.empty else 0
    strong_days = strong["time_utc"].dt.normalize()
    stack = strong_days.groupby(strong_days, sort=False).cumcount()
    marker_step = max(2.0, daily_max * 0.04)
    marker_base = daily_max + max(3.0, daily_max * 0.1)
    marker_y = marker_base + stack * marker_step
    marker_text = (
        strong["place"]
        + "<br>"
        + format_times(strong["time_utc"], display)
        + "<br>Magnitude "
        + strong["mag"].map("{:.1f}".format)
    )
    strong_markers = go.Scatter(
        x=strong_days,
        y=marker_y,
        mode="markers",
        marker={"color": colors["highlight"], "symbol": "triangle-up", "size": 10},
        text=marker_text,
        hovertemplate="%{text}<extra></extra>",
    )

    figure = go.Figure([bars, average_line, strong_markers])
    _style_time_figure(figure, display, "Events")
    figure.update_xaxes(tickformat="%d %b")
    figure.update_yaxes(rangemode="tozero")
    maximum = max(daily_max, float(marker_y.max()) if not marker_y.empty else 0)
    if maximum:
        figure.update_yaxes(range=[0, maximum * 1.1])
    return figure


def magnitude_time_figure(events: pd.DataFrame, display: Display = Display()) -> go.Figure:
    """Return one UTC-timestamped magnitude point per event, highlighting M6 and above."""
    colors = _chart_colors(display)
    shallow = depth_palette(display)[0]
    traces = []
    for mask, color in (
        (events["mag"] < 6, shallow),
        (events["mag"] >= 6, colors["highlight"]),
    ):
        selected = events.loc[mask]
        hover = (
            selected["place"]
            + "<br>"
            + format_times(selected["time_utc"], display)
            + "<br>Magnitude "
            + selected["mag"].map("{:.1f}".format)
        )
        traces.append(
            go.Scattergl(
                x=selected["time_utc"],
                y=selected["mag"],
                mode="markers",
                marker={"color": color, "size": 7},
                text=hover,
                hovertemplate="%{text}<extra></extra>",
            )
        )
    figure = go.Figure(traces)
    _style_time_figure(figure, display, "Magnitude")
    figure.update_xaxes(tickformat="%d %b")
    return figure


def energy_figure(energy: pd.DataFrame, display: Display = Display()) -> go.Figure:
    """Return the cumulative energy share as a UTC-timestamped step line."""
    colors = _chart_colors(display)
    hover = (
        format_times(energy["time_utc"], display)
        + "<br>Cumulative energy "
        + energy["share"].map("{:.1%}".format)
    )
    line = go.Scatter(
        x=energy["time_utc"],
        y=energy["share"],
        mode="lines",
        line={"color": colors["highlight"], "shape": "hv", "width": 2},
        text=hover,
        hovertemplate="%{text}<extra></extra>",
    )
    figure = go.Figure(line)
    _style_time_figure(figure, display, "Cumulative energy")
    figure.update_xaxes(tickformat="%d %b")
    figure.update_yaxes(range=[0, 1], tickformat=".0%", dtick=0.25)
    return figure


def _chart_colors(display: Display) -> dict[str, str]:
    """Return the bar, highlight, text and grid colors for the current theme."""
    return DARK_CHART_COLORS if display.dark else LIGHT_CHART_COLORS


def _style_time_figure(figure: go.Figure, display: Display, y_title: str) -> None:
    """Apply shared transparent backgrounds and theme-aware time-chart axes."""
    colors = _chart_colors(display)
    figure.update_layout(
        paper_bgcolor="rgba(0, 0, 0, 0)",
        plot_bgcolor="rgba(0, 0, 0, 0)",
        margin={"l": 58, "r": 18, "t": 28, "b": 48},
        showlegend=False,
        font={"color": colors["text"]},
    )
    figure.update_xaxes(
        type="date",
        linecolor=colors["grid"],
        tickfont={"color": colors["text"]},
        showgrid=False,
        ticks="outside",
        tickcolor=colors["grid"],
    )
    figure.update_yaxes(
        title_text=y_title,
        gridcolor=colors["grid"],
        zerolinecolor=colors["grid"],
        tickfont={"color": colors["text"]},
        ticks="outside",
        tickcolor=colors["grid"],
    )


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
