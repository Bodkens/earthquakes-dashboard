"""Settings page: sample placeholder, no settings yet."""

import dash
from dash import html

dash.register_page(__name__, path="/settings", name="Settings", order=4)

layout = html.Div(
    [
        html.H2("Settings"),
        html.P("Sample page. No settings yet."),
    ]
)

