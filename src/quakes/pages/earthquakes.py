"""Map page: event locations, the selected event and the most active regions."""

from typing import Any

import dash
from dash import Input, Output, Patch, callback, dcc, html
from dash.exceptions import PreventUpdate

from quakes.components.cards import empty_message, event_card, map_legend, region_bars
from quakes.components.charts import highlight_trace, map_figure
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
                        map_legend(),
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
        "heading": Output("map-heading", "children"),
        "event": Output("selected-event", "children"),
        "regions": Output("active-regions", "children"),
        "hidden": Output("map-content", "hidden"),
        "message": Output("map-empty", "children"),
    },
    inputs={"store": Input("filters", "data")},
)
def show_events(store: dict[str, Any] | None) -> dict[str, Any]:
    """Show the events that match the filters and select the strongest one."""
    filters = Filters.from_store(store)
    events = get_repository().select(filters)
    strongest = strongest_event(events)
    if strongest is None:
        kept = dict.fromkeys(("figure", "heading", "event", "regions"), dash.no_update)
        return {**kept, "click": None, "hidden": True, "message": empty_message()}
    world = filters.region == WORLD
    return {
        "figure": map_figure(events, filters.region, strongest),
        # Otherwise a second click on the same dot would not count as a change.
        "click": None,
        "heading": "Earthquakes worldwide" if world else f"Earthquakes: {filters.region}",
        "event": event_card(strongest),
        "regions": region_bars(top_regions(events)),
        "hidden": False,
        "message": None,
    }


@callback(
    Output("selected-event", "children", allow_duplicate=True),
    Output("map", "figure", allow_duplicate=True),
    Input("map", "clickData"),
    prevent_initial_call=True,
)
def select_event(click: dict[str, Any] | None) -> tuple[html.Div, Patch]:
    """Show the details of the clicked event and highlight it on the map."""
    if not click:
        raise PreventUpdate
    event = get_repository().get_event(click["points"][0]["customdata"])
    if event is None:
        raise PreventUpdate
    # Only the highlight changes, so the other dots are not sent again.
    figure = Patch()
    figure["data"][0] = highlight_trace(event)
    return event_card(event), figure
