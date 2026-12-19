"""Settings page: theme, time zone and units, saved in the browser."""

from typing import Any

import dash
import pandas as pd
from dash import Input, Output, State, callback, ctx, dcc, html

from quakes.components.display import (
    DEFAULT_SETTINGS,
    KILOMETERS,
    MILES,
    UTC,
    Display,
    format_depth,
    format_time,
    valid_settings,
    valid_timezone,
)
from quakes.data.filters import Filters
from quakes.data.repository import get_repository
from quakes.data.stats import strongest_event

dash.register_page(
    __name__, path="/settings", name="Settings", title="Settings", order=4, show_filters=False
)

# Left and top in percent, diameter in pixels and depth band of each dot.
PREVIEW_DOTS = (
    (11, 48, 12, "shallow"),
    (26, 69, 19, "middle"),
    (43, 31, 12, "deep"),
    (69, 72, 25, "shallow"),
    (88, 38, 12, "middle"),
)


def layout() -> html.Div:
    """Return the page. Its options stay unselected until the saved settings are read."""
    events = get_repository().select(Filters())
    return html.Div(
        [
            _section(
                "theme",
                "Theme",
                "Changes the pages, the charts and the map together.",
                [
                    _option("system", "System", "Follows your device", _preview("light", "dark")),
                    _option("light", "Light", "Always light", _preview("light")),
                    _option("dark", "Dark", "Always dark", _preview("dark")),
                ],
            ),
            html.Div(
                [
                    _section(
                        "timezone",
                        "Time zone",
                        "For times in event details and on hover. Daily charts always use UTC.",
                        timezone_options(None),
                    ),
                    _section(
                        "units",
                        "Units",
                        "For depth. Place descriptions keep the kilometers used by USGS.",
                        [
                            _option(KILOMETERS, "Kilometers", _deepest(events, KILOMETERS)),
                            _option(MILES, "Miles", _deepest(events, MILES)),
                        ],
                    ),
                ],
                className="columns",
            ),
            html.Div(
                [
                    html.P("Changes apply right away and are remembered in this browser."),
                    html.Button("Reset to defaults", id="settings-reset", className="button"),
                ],
                className="settings-footer",
            ),
        ]
    )


# One callback reads and saves, because two would depend on each other in a circle.
@callback(
    Output("settings", "data"),
    Output("setting-theme", "value"),
    Output("setting-timezone", "value"),
    Output("setting-units", "value"),
    Input("settings-reset", "n_clicks"),
    Input("setting-theme", "value"),
    Input("setting-timezone", "value"),
    Input("setting-units", "value"),
    State("settings", "data"),
)
def sync_settings(
    n_clicks: int | None, theme: str | None, timezone: str | None, units: str | None, saved: Any
) -> tuple[Any, Any, Any, Any]:
    """Show the saved settings when the page opens, then save every change."""
    chosen = {"theme": theme, "timezone": timezone, "units": units}
    if None in chosen.values():
        return dash.no_update, *valid_settings(saved).values()
    if ctx.triggered_id == "settings-reset":
        return DEFAULT_SETTINGS, *DEFAULT_SETTINGS.values()
    # Writing the options back could undo a newer choice made while this one was being saved.
    return chosen, dash.no_update, dash.no_update, dash.no_update


@callback(Output("setting-timezone", "options"), Input("display", "data"))
def timezone_options(display_store: dict[str, Any] | None) -> list[dict[str, Any]]:
    """Return the time zones, each with the time of the strongest event as an example."""
    event = strongest_event(get_repository().select(Filters()))
    local = Display(timezone=valid_timezone((display_store or {}).get("local_timezone")))
    utc_time = local_time = ""
    if event is not None:
        utc_time = format_time(event["time_utc"], Display())
        local_time = format_time(event["time_utc"], local)
        if local.city != UTC:
            local_time += f" in {local.city}"
    return [_option("utc", "UTC", utc_time), _option("local", "My local time", local_time)]


def _deepest(events: pd.DataFrame, units: str) -> str:
    """Return the largest depth as an example of the units."""
    if events.empty:
        return ""
    return f"Deepest event: {format_depth(events['depth_km'].max(), Display(units=units), 0)}"


def _section(
    name: str, title: str, description: str, options: list[dict[str, Any]]
) -> html.Section:
    """Return a card with the options of one setting."""
    return html.Section(
        [
            html.H2(title, id=f"{name}-title"),
            html.P(description, className="muted"),
            dcc.RadioItems(
                id=f"setting-{name}", options=options, className=f"options {name}-options"
            ),
        ],
        className="card",
        role="group",
        **{"aria-labelledby": f"{name}-title"},
    )


def _option(
    value: str, name: str, example: str, preview: html.Div | None = None
) -> dict[str, Any]:
    """Return one option, with a line of explanation below its name."""
    caption = html.Div(
        [html.Div(name, className="option-name"), html.Div(example, className="muted")],
        className="option-caption",
    )
    return {"value": value, "label": [caption] if preview is None else [preview, caption]}


def _preview(*themes: str) -> html.Div:
    """Return a small picture of a page. A second theme covers the right half."""
    return html.Div([_preview_page(theme) for theme in themes], className="preview")


def _preview_page(theme: str) -> html.Div:
    """Return the picture of a page in one theme."""
    dots = [
        html.Div(
            className="preview-dot",
            style={
                "left": f"{left}%",
                "top": f"{top}%",
                "width": size,
                "height": size,
                "background": f"var(--preview-{band})",
            },
        )
        for left, top, size, band in PREVIEW_DOTS
    ]
    return html.Div(
        [
            html.Div(className="preview-title"),
            html.Div(html.Div(dots, className="preview-map"), className="preview-card"),
        ],
        className=f"preview-page theme-{theme}",
    )
