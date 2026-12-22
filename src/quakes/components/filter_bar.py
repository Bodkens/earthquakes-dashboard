"""Filter bar shared by all pages that show events."""

from datetime import date
from typing import Any

from dash import dcc, html

from quakes.data.filters import AREAS, DEFAULT_MIN_MAGNITUDE, WORLD

BAR_ID = "filter-bar"
START_DATE_ID = "filter-start-date"
END_DATE_ID = "filter-end-date"
MAGNITUDE_ID = "filter-magnitude"
MAGNITUDE_LABEL_ID = "filter-magnitude-label"
REGION_ID = "filter-region"
RESET_ID = "filter-reset"
COUNT_ID = "filter-count"

MAGNITUDE_MIN = -3
MAGNITUDE_MAX = 7


def default_values(first_day: date, last_day: date) -> dict[str, Any]:
    """Return the default filters as dcc.Store values."""
    return {
        "start_date": first_day.isoformat(),
        "end_date": last_day.isoformat(),
        "min_magnitude": DEFAULT_MIN_MAGNITUDE,
        "region": WORLD,
    }


def format_magnitude(magnitude: float) -> str:
    """Return a magnitude with one decimal and a real minus sign."""
    return f"{magnitude:.1f}".replace("-", "−")


def filter_bar(first_day: date, last_day: date) -> html.Div:
    """Return the filter bar with the default values selected."""
    defaults = default_values(first_day, last_day)
    return html.Div(
        [
            html.Div(
                [
                    _field(
                        "From",
                        START_DATE_ID,
                        _date_picker(START_DATE_ID, first_day, last_day, first_day),
                    ),
                    _field(
                        "To",
                        END_DATE_ID,
                        _date_picker(END_DATE_ID, first_day, last_day, last_day),
                    ),
                    html.Div(
                        [
                            html.Div(
                                [
                                    "Minimum magnitude ",
                                    html.Strong(
                                        format_magnitude(defaults["min_magnitude"]),
                                        id=MAGNITUDE_LABEL_ID,
                                    ),
                                ],
                                className="field-label",
                            ),
                            dcc.Slider(
                                id=MAGNITUDE_ID,
                                min=MAGNITUDE_MIN,
                                max=MAGNITUDE_MAX,
                                step=0.1,
                                marks={MAGNITUDE_MIN: "−3", 0: "0", MAGNITUDE_MAX: "7"},
                                value=defaults["min_magnitude"],
                                allow_direct_input=False,
                            ),
                        ],
                        className="field field-magnitude",
                    ),
                    _field(
                        "Region",
                        REGION_ID,
                        dcc.Dropdown(
                            id=REGION_ID,
                            options=list(AREAS),
                            value=defaults["region"],
                            clearable=False,
                            searchable=False,
                        ),
                        "field-region",
                    ),
                    html.Button("Reset", id=RESET_ID, className="button"),
                    html.Div(id=COUNT_ID, className="event-count"),
                ],
                className="filter-controls",
            ),
            html.P(
                "Below magnitude 4.5, events are recorded mainly in the United States, "
                "so continent counts are less comparable. Continent filters use mapped "
                "land and island boundaries; offshore events are not assigned.",
                className="muted",
            ),
        ],
        id=BAR_ID,
        className="card",
    )


def event_count(count: int) -> list[Any]:
    """Return the text with the number of matching events."""
    return [html.Strong(f"{count:,}"), " event shown" if count == 1 else " events shown"]


def _field(
    label: str, control_id: str, control: dcc.DatePickerSingle | dcc.Dropdown, class_name: str = ""
) -> html.Div:
    """Return a control with its label above it."""
    return html.Div(
        [html.Label(label, htmlFor=control_id, className="field-label"), control],
        className=f"field {class_name}".strip(),
    )


def _date_picker(
    picker_id: str, first_day: date, last_day: date, value: date
) -> dcc.DatePickerSingle:
    """Return a date picker limited to the days of the dataset."""
    return dcc.DatePickerSingle(
        id=picker_id,
        date=value.isoformat(),
        min_date_allowed=first_day.isoformat(),
        max_date_allowed=last_day.isoformat(),
        display_format="DD.MM.YYYY",
        first_day_of_week=1,
    )
