"""Cards, the map legend and messages."""

import pandas as pd
from dash import html

from quakes.components.charts import depth_labels, depth_palette, dot_size
from quakes.components.display import Display, format_depth, format_number, format_time

LEGEND_MAGNITUDES = ((4.5, "4.5"), (5, "5"), (6, "6"), (7, "7+"))


def event_card(event: pd.Series, display: Display = Display()) -> html.Div:
    """Return the details of one event."""
    details = {
        f"Time ({display.city})": format_time(event["time_utc"], display),
        "Depth": format_depth(event["depth_km"], display),
        "Latitude": format_number(event["latitude"], 3),
        "Longitude": format_number(event["longitude"], 3),
    }
    return html.Div(
        [
            html.Div(f"M {format_number(event['mag'], 1)}", className="event-magnitude"),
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


def map_legend(display: Display = Display()) -> html.Div:
    """Return the meaning of the dot colors and sizes."""
    depths = [
        _legend_item(label, 11, color)
        for label, color in zip(depth_labels(display), depth_palette(display))
    ]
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
