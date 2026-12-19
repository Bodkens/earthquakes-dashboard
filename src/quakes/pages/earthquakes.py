"""Map page: event locations, the selected event and the most active regions."""

from typing import Any

import dash
import pandas as pd
from dash import Input, Output, Patch, State, callback, ctx, dcc, html
from dash.exceptions import PreventUpdate

from quakes.components.cards import empty_message, event_card, map_legend, region_bars
from quakes.components.charts import highlight_trace, map_figure
from quakes.components.display import Display
from quakes.data.filters import WORLD, Filters
from quakes.data.repository import get_repository
from quakes.data.stats import strongest_event, top_regions

dash.register_page(
    __name__, path="/", name="Map", title="Event locations on the map", order=1
)

layout = html.Div(
    [
        html.Div(id="map-empty"),
        html.Div(
            [
                html.Section(
                    [
                        html.H2(id="map-heading"),
                        html.P(
                            "Hover for place and time, click a dot for details.", className="muted"
                        ),
                        html.Div(dcc.Graph(id="map", responsive=True), className="map"),
                        html.Div(id="map-legend"),
                    ],
                    className="card",
                ),
                html.Div(
                    [
                        html.Section(
                            [html.H2("Selected event"), html.Div(id="selected-event")],
                            className="card",
                        ),
                        html.Section(
                            [
                                html.H2("Most active regions"),
                                html.P("By region, for the current filters.", className="muted"),
                                html.Div(id="active-regions"),
                            ],
                            className="card",
                        ),
                    ],
                    className="columns",
                ),
            ],
            id="map-content",
            hidden=True,
        ),
    ]
)


@callback(
    output={
        "figure": Output("map", "figure"),
        "click": Output("map", "clickData"),
        "legend": Output("map-legend", "children"),
        "heading": Output("map-heading", "children"),
        "event": Output("selected-event", "children"),
        "regions": Output("active-regions", "children"),
        "hidden": Output("map-content", "hidden"),
        "message": Output("map-empty", "children"),
    },
    inputs={"store": Input("filters", "data"), "display_store": Input("display", "data")},
    state={"click": State("map", "clickData")},
)
def show_events(
    store: dict[str, Any] | None,
    display_store: dict[str, Any] | None = None,
    click: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Show the events that match the filters and select the strongest one.

    The clicked event stays selected if only the display settings have changed.
    """
    display = Display.from_store(display_store)
    filters = Filters.from_store(store)
    events = get_repository().select(filters)
    clicked = _clicked_event(click) if click and _only_display_changed() else None
    selected = strongest_event(events) if clicked is None else clicked
    if selected is None:
        kept = dict.fromkeys(("figure", "legend", "heading", "event", "regions"), dash.no_update)
        return {**kept, "click": None, "hidden": True, "message": empty_message()}
    world = filters.region == WORLD
    return {
        "figure": map_figure(events, filters.region, selected, display),
        # Otherwise a second click on the same dot would not count as a change.
        "click": None if clicked is None else dash.no_update,
        "legend": map_legend(display),
        "heading": "Earthquakes worldwide" if world else f"Earthquakes: {filters.region}",
        "event": event_card(selected, display),
        "regions": region_bars(top_regions(events)),
        "hidden": False,
        "message": None,
    }


@callback(
    Output("selected-event", "children", allow_duplicate=True),
    Output("map", "figure", allow_duplicate=True),
    Input("map", "clickData"),
    State("display", "data"),
    prevent_initial_call=True,
)
def select_event(
    click: dict[str, Any] | None, display_store: dict[str, Any] | None = None
) -> tuple[html.Div, Patch]:
    """Show the details of the clicked event and highlight it on the map."""
    if not click:
        raise PreventUpdate
    event = _clicked_event(click)
    if event is None:
        raise PreventUpdate
    display = Display.from_store(display_store)
    # Only the highlight changes, so the other dots are not sent again.
    figure = Patch()
    figure["data"][0] = highlight_trace(event, display)
    return event_card(event, display), figure


def _clicked_event(click: dict[str, Any]) -> pd.Series | None:
    """Return the event of a click on the map, or None if its id is unknown."""
    return get_repository().get_event(click["points"][0]["customdata"])


def _only_display_changed() -> bool:
    """Return whether the current callback runs only because of the display settings."""
    return set(ctx.triggered_prop_ids) == {"display.data"}
