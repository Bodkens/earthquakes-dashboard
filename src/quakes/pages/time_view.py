"""Time page: sample placeholder, no data yet.

Named time_view rather than time so it can't be confused with the standard library module.
"""

import dash
from dash import html

dash.register_page(__name__, path="/time", name="Time", order=3)

layout = html.Div(
    [
        html.H2("Time"),
        html.P("Sample page. No data yet."),
    ]
)
