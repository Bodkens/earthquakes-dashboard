"""Dash app: the frame around every page and the shared filters. Pages live in quakes/pages/."""

import sys
from datetime import date
from typing import Any

import dash
from dash import ClientsideFunction, Dash, Input, Output, ctx, dcc, html

from quakes.components.display import DEFAULT_SETTINGS
from quakes.components.filter_bar import (
    BAR_ID,
    COUNT_ID,
    END_DATE_ID,
    MAGNITUDE_ID,
    MAGNITUDE_LABEL_ID,
    REGION_ID,
    RESET_ID,
    START_DATE_ID,
    default_values,
    event_count,
    filter_bar,
    format_magnitude,
)
from quakes.data.filters import Filters
from quakes.data.loader import DataUnavailableError, load_events
from quakes.data.repository import DataRepository, get_repository, set_repository

STORE_ID = "filters"
SETTINGS_ID = "settings"
DISPLAY_ID = "display"
DEVICE_THEME_ID = "device-theme"
THEME_SCRIPT = "theme.js"


def create_app() -> Dash:
    """Load the data, then create the Dash app."""
    set_repository(DataRepository(load_events()))
    app = Dash(
        __name__, use_pages=True, title="Earthquakes dashboard", assets_ignore=THEME_SCRIPT
    )
    # Dash loads scripts after the page is drawn, which would show a light page before a dark one.
    script = f'<script src="{app.get_asset_url(THEME_SCRIPT)}"></script>'
    app.index_string = app.index_string.replace("{%css%}", script + "\n        {%css%}")
    app.layout = page_frame(*get_repository().date_range())
    register_callbacks(app)
    return app


def page_frame(first_day: date, last_day: date) -> html.Div:
    """Return the navigation, title, filter bar and footer around the current page."""
    return html.Div(
        [
            dcc.Location(id="url"),
            dcc.Store(id=STORE_ID, data=default_values(first_day, last_day)),
            dcc.Store(id=SETTINGS_ID, data=DEFAULT_SETTINGS, storage_type="local"),
            dcc.Store(id=DISPLAY_ID),
            dcc.Store(id=DEVICE_THEME_ID),
            html.Nav(id="navigation"),
            html.H1(id="page-title"),
            filter_bar(first_day, last_day),
            dash.page_container,
            html.Footer(
                f"Snapshot, {first_day.day} {first_day:%B} to {last_day.day} {last_day:%B %Y} (UTC)"
                " · Source: USGS via leorigasaki54/earthquake-events-180d on Hugging Face, CC0"
            ),
        ],
        className="frame",
    )


def register_callbacks(app: Dash) -> None:
    """Connect the filter bar, the page frame and the display settings.

    The callbacks belong to this app. Dash would give global ones only to the first app created.
    """
    app.callback(
        Output("navigation", "children"),
        Output("page-title", "children"),
        Output(BAR_ID, "hidden"),
        Input("url", "pathname"),
    )(show_page)
    app.callback(
        Output(STORE_ID, "data"),
        Input(START_DATE_ID, "date"),
        Input(END_DATE_ID, "date"),
        Input(MAGNITUDE_ID, "value"),
        Input(REGION_ID, "value"),
        prevent_initial_call=True,
    )(store_filters)
    app.callback(
        Output(START_DATE_ID, "date"),
        Output(END_DATE_ID, "date"),
        Output(MAGNITUDE_ID, "value"),
        Output(REGION_ID, "value"),
        Input(RESET_ID, "n_clicks"),
        prevent_initial_call=True,
    )(reset_filters)
    app.callback(Output(COUNT_ID, "children"), Input(STORE_ID, "data"))(count_events)
    app.callback(
        Output(MAGNITUDE_LABEL_ID, "children"),
        Input(MAGNITUDE_ID, "drag_value"),
        Input(MAGNITUDE_ID, "value"),
        prevent_initial_call=True,
    )(show_magnitude)
    app.clientside_callback(
        ClientsideFunction("display", "resolve"),
        Output(DISPLAY_ID, "data"),
        Input(SETTINGS_ID, "data"),
        Input(DEVICE_THEME_ID, "data"),
    )


def show_page(pathname: str | None) -> tuple[list[dcc.Link], str, bool]:
    """Return the navigation, the page title and whether the filter bar is hidden."""
    path = "/" + (pathname or "").strip("/")
    pages = sorted(dash.page_registry.values(), key=lambda page: page["order"])
    links = [
        dcc.Link(
            page["name"],
            href=page["relative_path"],
            className="nav-link active" if page["path"] == path else "nav-link",
        )
        for page in pages
    ]
    current = next((page for page in pages if page["path"] == path), None)
    if current is None:
        return links, "Page not found", True
    return links, current["title"], not current.get("show_filters", True)


def store_filters(
    start_date: str | None, end_date: str | None, min_magnitude: float, region: str
) -> dict[str, Any]:
    """Return the values of the filter bar in the form read by Filters.from_store()."""
    return {
        "start_date": start_date,
        "end_date": end_date,
        # Slider steps can give 2.4000000000000004, which would leave out magnitude 2.4.
        "min_magnitude": round(min_magnitude, 1),
        "region": region,
    }


def reset_filters(n_clicks: int | None) -> tuple[str, str, float, str]:
    """Return the default value of every control."""
    defaults = default_values(*get_repository().date_range())
    return (
        defaults["start_date"],
        defaults["end_date"],
        defaults["min_magnitude"],
        defaults["region"],
    )


def count_events(store: dict[str, Any] | None) -> list[Any]:
    """Return the text with the number of events that match the filters."""
    return event_count(len(get_repository().select(Filters.from_store(store))))


def show_magnitude(drag_value: float | None, value: float) -> str:
    """Return the number next to the slider label, following the handle while it moves."""
    dragged = f"{MAGNITUDE_ID}.drag_value" in ctx.triggered_prop_ids
    return format_magnitude(drag_value if dragged and drag_value is not None else value)


def main() -> None:
    """Start the dashboard, or exit with a message if the data is unavailable."""
    try:
        app = create_app()
    except DataUnavailableError as error:
        sys.exit(str(error))
    app.run(debug=True)


if __name__ == "__main__":
    main()
