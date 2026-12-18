"""Earthquakes page: sample map, one dot per point."""

import dash
import plotly.graph_objects as go
from dash import dcc, html

dash.register_page(__name__, path="/", name="Earthquakes", order=1)

# Three sample points, just to see a map on screen.
figure = go.Figure(
    go.Scattermap(
        lat=[61.3, 33.3, 35.7],
        lon=[-152.2, -116.3, 139.7],
        mode="markers",
        marker=dict(size=14, color="#c0392b"),
        text=["Alaska", "California", "Japan", "New Zealand"],
    )
)
figure.update_layout(
    map=dict(style="carto-positron", zoom=1, center=dict(lat=20, lon=0)),
    margin=dict(l=0, r=0, t=0, b=0),
)

layout = html.Div(
    [
        html.H2("Earthquakes"),
        dcc.Graph(figure=figure, style={"height": "70vh"}),
    ]
)
