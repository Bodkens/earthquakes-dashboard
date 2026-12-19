"""Cards, the map legend and messages."""

import pandas as pd
from dash import html

from quakes.components.charts import DEPTH_BANDS, dot_size

LEGEND_MAGNITUDES = ((4.5, "4.5"), (5, "5"), (6, "6"), (7, "7+"))


def event_card(event: pd.Series) -> html.Div:
    """Return the details of one event."""
    time = event["time_utc"]
    details = {
        "Time (UTC)": f"{time.day} {time:%B %Y, %H:%M}",
        "Depth": _number(event["depth_km"], 1) + " km",
        "Latitude": _number(event["latitude"], 3),
        "Longitude": _number(event["longitude"], 3),
    }
    return html.Div(
        [
            html.Div(f"M {_number(event['mag'], 1)}", className="event-magnitude"),
            html.Div(event["place"], className="event-place"),
            html.Dl(
                [
                    html.Div([html.Dt(name), html.Dd(value)])
                    for name, value in details.items()
                ],
                className="event-details",
            ),
            html.A("Open on USGS", href=event["url"], target="_blank", rel="noopener noreferrer"),
        ]
    )


def region_bars(counts: pd.Series) -> html.Div:
    """Return one bar per region. The longest belongs to the largest count."""
    return html.Div(
        [
            html.Div(
                [
                    html.Div([html.Span(region), html.Span(f"{count:,}")], className="bar-label"),
                    html.Div(
                        html.Div(
                            className="bar-fill", style={"width": f"{count / counts.max():.1%}"}
                        ),
                        className="bar-track",
                    ),
                ],
                className="region-bar",
            )
            for region, count in counts.items()
        ]
    )


def map_legend() -> html.Div:
    """Return the meaning of the dot colors and sizes."""
    depths = [_legend_item(label, 11, color) for label, _, color in DEPTH_BANDS]
    magnitudes = [
        _legend_item(label, float(dot_size(magnitude))) for magnitude, label in LEGEND_MAGNITUDES
    ]
    return html.Div(
        [
            html.Div([html.Strong("Depth"), *depths], className="legend-group"),
            html.Div([html.Strong("Magnitude"), *magnitudes], className="legend-group"),
        ],
        className="legend",
    )


def empty_message() -> html.Div:
    """Return the message shown instead of a page's content when no events match."""
    return html.Div(
        [
            html.H2("No events match"),
            html.P("Change the filters or press Reset.", className="muted"),
        ],
        className="card empty-message",
    )


def _legend_item(label: str, size: float, color: str | None = None) -> html.Span:
    """Return a dot with its label. Without a color, the stylesheet sets a neutral one."""
    style = {"width": size, "height": size}
    if color is not None:
        style["background"] = color
    return html.Span([html.Span(className="legend-dot", style=style), label], className="legend-item")


def _number(value: float, decimals: int) -> str:
    """Return a number with a real minus sign."""
    return f"{value:.{decimals}f}".replace("-", "−")
