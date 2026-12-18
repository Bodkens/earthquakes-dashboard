"""Statistics page: sample placeholder, no data yet."""

import dash
from dash import html

dash.register_page(__name__, path="/statistics", name="Statistics", order=2)

layout = html.Div(
    [
        html.H2("Statistics"),
        html.P("Sample page. No data yet."),
    ]
)
