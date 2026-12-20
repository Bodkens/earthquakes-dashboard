"""Statistics page: summaries and distributions for the selected earthquakes."""

from typing import Any

import dash
import pandas as pd
from dash import Input, Output, callback, dcc, html

from quakes.components.cards import (
    empty_message,
    stat_card,
    strongest_table,
    summary_table,
)
from quakes.components.charts import depth_figure, magnitude_figure
from quakes.components.display import (
    KILOMETERS,
    Display,
    convert_depth,
    format_date,
    format_depth,
    format_number,
)
from quakes.data.filters import Filters
from quakes.data.repository import get_repository
from quakes.data.stats import depth_counts, magnitude_counts, strongest_events, summary

dash.register_page(
    __name__, path="/statistics", name="Statistics", title="Dataset statistics", order=2
)

layout = html.Div(
    [
        html.Div(id="statistics-empty"),
        html.Div(
            [
                html.Div(id="statistics-cards", className="statistics-cards"),
                html.Div(
                    [
                        html.Section(
                            [
                                html.H2(id="magnitude-heading"),
                                html.P(
                                    "Events per magnitude range, log scale. "
                                    "Red marks magnitude 6 and above.",
                                    className="muted",
                                ),
                                html.Div(
                                    dcc.Graph(id="magnitude-chart", responsive=True),
                                    className="statistics-graph",
                                ),
                            ],
                            className="card statistics-panel",
                        ),
                        html.Section(
                            [
                                html.H2(id="depth-heading"),
                                html.P(id="depth-note", className="muted"),
                                html.Div(
                                    dcc.Graph(id="depth-chart", responsive=True),
                                    className="statistics-graph",
                                ),
                            ],
                            className="card statistics-panel",
                        ),
                    ],
                    className="statistics-columns",
                ),
                html.Div(
                    [
                        html.Div(id="statistics-summary"),
                        html.Div(id="statistics-strongest"),
                    ],
                    className="statistics-tables",
                ),
            ],
            id="statistics-content",
            hidden=True,
        ),
    ]
)


@callback(
    output={
        "cards": Output("statistics-cards", "children"),
        "magnitude_heading": Output("magnitude-heading", "children"),
        "magnitude_figure": Output("magnitude-chart", "figure"),
        "depth_heading": Output("depth-heading", "children"),
        "depth_note": Output("depth-note", "children"),
        "depth_figure": Output("depth-chart", "figure"),
        "summary": Output("statistics-summary", "children"),
        "strongest": Output("statistics-strongest", "children"),
        "hidden": Output("statistics-content", "hidden"),
        "message": Output("statistics-empty", "children"),
    },
    inputs={
        "store": Input("filters", "data"),
        "display_store": Input("display", "data"),
    },
)
def show_statistics(
    store: dict[str, Any] | None, display_store: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Render every statistic from the same filtered selection."""
    display = Display.from_store(display_store)
    filters = Filters.from_store(store)
    events = get_repository().select(filters)
    if events.empty:
        unchanged = dict.fromkeys(
            (
                "cards",
                "magnitude_heading",
                "magnitude_figure",
                "depth_heading",
                "depth_note",
                "depth_figure",
                "summary",
                "strongest",
            ),
            dash.no_update,
        )
        return {**unchanged, "hidden": True, "message": empty_message()}

    summary_values = summary(events)
    valid_magnitudes = events["mag"].dropna()
    valid_depths = events["depth_km"].dropna()
    displayable_events = events.dropna(subset=["mag", "place", "time_utc", "depth_km"])
    top_events = strongest_events(displayable_events)
    strongest = top_events.iloc[0] if not top_events.empty else None

    magnitude_median = summary_values.loc["50%", "mag"]
    depth_median = summary_values.loc["50%", "depth_km"]
    deepest = valid_depths.max() if not valid_depths.empty else float("nan")
    below_five = (
        round(valid_magnitudes.lt(5).mean() * 100) if not valid_magnitudes.empty else None
    )
    shallow = (
        round(valid_depths.lt(70).mean() * 100) if not valid_depths.empty else None
    )

    cards = [
        stat_card(
            "Events",
            f"{len(events):,}",
            f"magnitude {format_number(filters.min_magnitude, 1)} and above",
        ),
        stat_card(
            "Median magnitude",
            _format_statistic(magnitude_median, 1),
            f"{below_five}% are below magnitude 5"
            if below_five is not None
            else "No magnitude values are available",
        ),
        stat_card(
            "Strongest event",
            html.Span(
                f"M {format_number(strongest['mag'], 1)}",
                className="stat-value-accent",
            )
            if strongest is not None
            else "–",
            f"{strongest['place']}, {format_date(strongest['time_utc'], display)}"
            if strongest is not None
            else "No complete event details",
        ),
        stat_card(
            "Median depth",
            format_depth(float(depth_median), display, decimals=0)
            if pd.notna(depth_median)
            else "–",
            f"deepest {format_depth(float(deepest), display, decimals=0)}"
            if pd.notna(deepest)
            else "No depth values are available",
        ),
    ]

    shallow_limit = convert_depth(70, display)
    threshold_decimals = 0 if display.units == KILOMETERS else 1
    shallow_heading = (
        f"{shallow}% are shallower than "
        f"{format_number(shallow_limit, threshold_decimals)} {display.units}"
        if shallow is not None
        else "Depth distribution"
    )
    bin_width = convert_depth(25, display)
    exact_ten_count = int(valid_depths.eq(10).sum())
    depth_note = (
        f"Events per {format_number(bin_width, threshold_decimals)} {display.units}. "
        f"{exact_ten_count:,} events sit at exactly "
        f"{format_depth(10, display, decimals=threshold_decimals)}, "
        "a common USGS default when depth is uncertain."
        if exact_ten_count != 1
        else f"Events per {format_number(bin_width, threshold_decimals)} {display.units}. "
        f"1 event sits at exactly "
        f"{format_depth(10, display, decimals=threshold_decimals)}, "
        "a common USGS default when depth is uncertain."
    )

    return {
        "cards": cards,
        "magnitude_heading": "Strong quakes are rare",
        "magnitude_figure": magnitude_figure(
            magnitude_counts(events.dropna(subset=["mag"])), display
        ),
        "depth_heading": shallow_heading,
        "depth_note": depth_note,
        "depth_figure": depth_figure(
            depth_counts(events.dropna(subset=["depth_km"])), display
        ),
        "summary": summary_table(summary_values, display),
        "strongest": strongest_table(top_events, display),
        "hidden": False,
        "message": None,
    }


def _format_statistic(value: float, decimals: int) -> str:
    """Return a formatted statistic, using a dash when it is unavailable."""
    return "–" if pd.isna(value) else format_number(float(value), decimals)
