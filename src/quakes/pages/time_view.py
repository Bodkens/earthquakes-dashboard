"""Time page: daily counts, event magnitudes and cumulative energy."""

from typing import Any

import dash
from dash import Input, Output, callback, dcc, html

from quakes.components.cards import daily_legend, empty_message, stat_card
from quakes.components.charts import daily_figure, energy_figure, magnitude_time_figure
from quakes.components.display import Display, format_date, format_number
from quakes.data.filters import Filters
from quakes.data.repository import get_repository
from quakes.data.stats import (
    cumulative_energy,
    daily_counts,
    rolling_average,
    strongest_event,
)

dash.register_page(
    __name__, path="/time", name="Time", title="Progression in time", order=3
)

layout = html.Div(
    [
        html.Div(id="time-empty"),
        html.Div(
            [
                html.Div(id="time-cards", className="time-cards"),
                html.Section(
                    [
                        html.H2("Daily number of events"),
                        html.Div(id="time-daily-legend", className="time-daily-legend"),
                        html.Div(
                            dcc.Graph(id="daily-chart", responsive=True),
                            className="time-daily-graph",
                        ),
                    ],
                    className="card time-panel",
                ),
                html.Div(
                    [
                        html.Section(
                            [
                                html.H2("Magnitude over time"),
                                html.P(
                                    "One dot per event. Red marks magnitude 6 and above.",
                                    className="muted",
                                ),
                                html.Div(
                                    dcc.Graph(id="magnitude-time-chart", responsive=True),
                                    className="time-secondary-graph",
                                ),
                            ],
                            className="card time-panel",
                        ),
                        html.Section(
                            [
                                html.H2(id="energy-heading"),
                                html.P(id="energy-note", className="muted"),
                                html.Div(
                                    dcc.Graph(id="energy-chart", responsive=True),
                                    className="time-secondary-graph",
                                ),
                            ],
                            className="card time-panel",
                        ),
                    ],
                    className="time-bottom-charts",
                ),
            ],
            id="time-content",
            hidden=True,
        ),
    ]
)


@callback(
    output={
        "cards": Output("time-cards", "children"),
        "daily_legend": Output("time-daily-legend", "children"),
        "daily_figure": Output("daily-chart", "figure"),
        "magnitude_figure": Output("magnitude-time-chart", "figure"),
        "energy_heading": Output("energy-heading", "children"),
        "energy_note": Output("energy-note", "children"),
        "energy_figure": Output("energy-chart", "figure"),
        "hidden": Output("time-content", "hidden"),
        "message": Output("time-empty", "children"),
    },
    inputs={
        "store": Input("filters", "data"),
        "display_store": Input("display", "data"),
    },
)
def show_time(
    store: dict[str, Any] | None, display_store: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Render all time statistics from one filtered selection."""
    display = Display.from_store(display_store)
    filters = Filters.from_store(store)
    events = get_repository().select(filters)
    if events.empty:
        unchanged = dict.fromkeys(
            (
                "cards",
                "daily_legend",
                "daily_figure",
                "magnitude_figure",
                "energy_heading",
                "energy_note",
                "energy_figure",
            ),
            dash.no_update,
        )
        return {**unchanged, "hidden": True, "message": empty_message()}

    counts = daily_counts(events, filters.start_date, filters.end_date)
    average = rolling_average(counts)
    strong = events.loc[events["mag"] >= 6]
    energy = cumulative_energy(events)
    strongest = strongest_event(events)
    if strongest is None:
        raise RuntimeError("A non-empty event selection must have a strongest event.")

    strongest_share = energy["energy_j"].max() / energy["energy_j"].sum()
    busiest_day = counts.idxmax()
    cards = [
        stat_card(
            "Events per day",
            format_number(float(counts.mean()), 0),
            f"average over {len(counts)} days",
        ),
        stat_card(
            "Busiest day",
            f"{int(counts.max()):,} events",
            format_date(busiest_day, Display(), include_year=False),
        ),
        stat_card(
            "Magnitude 6 and above",
            html.Span(f"{len(strong):,}", className="stat-value-accent"),
            "marked in red below",
        ),
    ]
    strongest_date = format_date(strongest["time_utc"], display, include_year=False)

    return {
        "cards": cards,
        "daily_legend": daily_legend(display),
        "daily_figure": daily_figure(counts, average, strong, display),
        "magnitude_figure": magnitude_time_figure(events, display),
        "energy_heading": f"One quake released {strongest_share:.0%} of the energy",
        "energy_note": (
            f"The M {format_number(strongest['mag'], 1)} in the {strongest['place']} "
            f"on {strongest_date}. Cumulative share, with E = 10^(1.5 M + 4.8) joules."
        ),
        "energy_figure": energy_figure(energy, display),
        "hidden": False,
        "message": None,
    }
