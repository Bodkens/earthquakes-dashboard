"""Dash app: navigation and page container. Pages live in quakes/pages/."""

import dash
from dash import Dash, dcc, html

app = Dash(__name__, use_pages=True, title="Earthquakes dashboard")

# Every module in pages/ that calls register_page appears here, in its `order`.
pages = sorted(dash.page_registry.values(), key=lambda page: page["order"])

app.layout = html.Div(
    [
        html.Nav(
            [
                dcc.Link(page["name"], href=page["relative_path"], style={"marginRight": "16px"})
                for page in pages
            ]
        ),
        dash.page_container,
    ],
    style={"padding": "24px", "fontFamily": "sans-serif"},
)


def main():
    app.run(debug=True)


if __name__ == "__main__":
    main()
