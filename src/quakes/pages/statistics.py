"""Statistics page: sample placeholder, no data yet."""

import dash
from dash import html

dash.register_page(__name__, path="/statistics", name="Statistics", title="Dataset statistics", order=2)

layout = html.Div(html.P("Sample page. No data yet."), className="card")
