"""Cards, the map legend and messages."""

import pandas as pd
from dash import html

from quakes.components.charts import (
    DARK_CHART_COLORS,
    LIGHT_CHART_COLORS,
    depth_labels,
    depth_palette,
    dot_size,
)
from quakes.components.display import (
    Display,
    convert_depth,
    format_date,
    format_depth,
    format_number,
    format_time,
)

LEGEND_MAGNITUDES = ((4.5, "4.5"), (5, "5"), (6, "6"), (7, "7+"))
SUMMARY_ROWS = (
    ("Mean", "mean"),
    ("Standard deviation", "std"),
    ("Minimum", "min"),
    ("25th percentile", "25%"),
    ("Median", "50%"),
    ("75th percentile", "75%"),
    ("Maximum", "max"),
)


def stat_card(label: str, value: str | html.Span, note: str) -> html.Section:
    """Return one statistic card with a label, prominent value and note."""
    return html.Section(
        [
            html.Div(label, className="stat-card-label muted"),
            html.Div(value, className="stat-card-value"),
            html.P(note, className="stat-card-note muted"),
        ],
        className="card stat-card",
    )


def summary_table(summary: pd.DataFrame, display: Display = Display()) -> html.Section:
    """Return descriptive magnitude and depth statistics in a table."""
    rows = [
        html.Tr(
            [
                html.Th(label, scope="row"),
                html.Td(_format_statistic(summary.loc[key, "mag"], 2)),
                html.Td(
                    _format_statistic(
                        convert_depth(summary.loc[key, "depth_km"], display), 1
                    )
                ),
            ]
        )
        for label, key in SUMMARY_ROWS
    ]
    return html.Section(
        [
            html.H2("Summary"),
            html.Table(
                [
                    html.Thead(
                        html.Tr(
                            [
                                html.Th("Statistic", scope="col"),
                                html.Th("Magnitude", scope="col"),
                                html.Th(f"Depth ({display.units})", scope="col"),
                            ]
                        )
                    ),
                    html.Tbody(rows),
                ],
                className="statistics-table summary-table",
            ),
        ],
        className="card statistics-table-card",
    )


def strongest_table(events: pd.DataFrame, display: Display = Display()) -> html.Section:
    """Return the supplied strongest events with their date, depth and magnitude."""
    rows = [
        html.Tr(
            [
                html.Td(event["place"]),
                html.Td(format_date(event["time_utc"], display, include_year=False)),
                html.Td(format_depth(event["depth_km"], display, decimals=0)),
                html.Td(html.Strong(format_number(event["mag"], 1))),
            ]
        )
        for _, event in events.iterrows()
    ]
    return html.Section(
        [
            html.H2("Strongest events"),
            html.Table(
                [
                    html.Thead(
                        html.Tr(
                            [
                                html.Th("Place", scope="col"),
                                html.Th("Date", scope="col"),
                                html.Th("Depth", scope="col"),
                                html.Th("Mag.", scope="col"),
                            ]
                        )
                    ),
                    html.Tbody(rows),
                ],
                className="statistics-table strongest-table",
            ),
        ],
        className="card statistics-table-card",
    )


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


def daily_legend(display: Display = Display()) -> html.Div:
    """Return the visual key for daily counts, their average and strong events."""
    colors = DARK_CHART_COLORS if display.dark else LIGHT_CHART_COLORS
    return html.Div(
        [
            html.Span(
                [
                    html.Span(
                        className="legend-dot",
                        style={
                            "width": 10,
                            "height": 12,
                            "borderRadius": 2,
                            "background": colors["bar"],
                        },
                    ),
                    "events per day",
                ],
                className="legend-item",
            ),
            html.Span(
                [
                    html.Span(
                        style={
                            "width": 18,
                            "height": 0,
                            "borderTop": f"2px solid {colors['text']}",
                        }
                    ),
                    "average of the last 7 days",
                ],
                className="legend-item",
            ),
            html.Span(
                [
                    html.Span(
                        className="legend-dot",
                        style={
                            "width": 12,
                            "height": 10,
                            "background": colors["highlight"],
                            "clipPath": "polygon(50% 0, 0 100%, 100% 100%)",
                        },
                    ),
                    "magnitude 6 and above",
                ],
                className="legend-item",
            ),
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


def _format_statistic(value: float, decimals: int) -> str:
    """Return a formatted statistic, using a dash when it is unavailable."""
    return "–" if pd.isna(value) else format_number(value, decimals)
