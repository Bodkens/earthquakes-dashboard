"""Dash app: navigation and page container. Pages live in quakes/pages/."""

import sys

import dash
from dash import Dash, dcc, html

from quakes.data.loader import DataUnavailableError, load_events
from quakes.data.repository import DataRepository, set_repository


def create_app() -> Dash:
    """Load the data, then create the Dash app."""
    set_repository(DataRepository(load_events()))

    app = Dash(__name__, use_pages=True, title="Earthquakes dashboard")

    # Every module in pages/ that calls register_page appears here, in its `order`.
    pages = sorted(dash.page_registry.values(), key=lambda page: page["order"])

    app.layout = html.Div(
        [
            html.Nav(
                [
                    dcc.Link(
                        page["name"], href=page["relative_path"], style={"marginRight": "16px"}
                    )
                    for page in pages
                ]
            ),
            dash.page_container,
        ],
        style={"padding": "24px", "fontFamily": "sans-serif"},
    )
    return app


def main() -> None:
    """Start the dashboard, or exit with a message if the data is unavailable."""
    try:
        app = create_app()
    except DataUnavailableError as error:
        sys.exit(str(error))
    app.run(debug=True)


if __name__ == "__main__":
    main()
