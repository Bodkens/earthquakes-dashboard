"""Settings page: sample placeholder, no settings yet."""

import dash
from dash import html

dash.register_page(
    __name__, path="/settings", name="Settings", title="Settings", order=4, show_filters=False
)

layout = html.Div(html.P("Sample page. No settings yet."), className="card")

