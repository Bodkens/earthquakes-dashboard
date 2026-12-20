"""Tests for the map figure."""

from datetime import date

import pandas as pd
import plotly.graph_objects as go
import pytest

from quakes.components.charts import (
    DARK_DEPTH_COLORS,
    LIGHT_DEPTH_COLORS,
    VIEWS,
    daily_figure,
    depth_figure,
    depth_colors,
    depth_labels,
    dot_size,
    energy_figure,
    highlight_trace,
    magnitude_figure,
    magnitude_time_figure,
    map_figure,
)
from quakes.components.display import Display
from quakes.data.filters import AREAS, WORLD
from quakes.data.stats import (
    cumulative_energy,
    daily_counts,
    depth_counts,
    magnitude_counts,
    rolling_average,
)


def test_magnitude_figure_bins_and_highlights() -> None:
    """Magnitude bins have readable labels, count labels and red bars from 6."""
    counts = pd.Series([2, 0, 15, 1200], index=[-1.0, -0.5, 5.5, 6.0])
    figure = magnitude_figure(counts)
    bars = figure.data[0]
    assert list(bars.x) == ["−1.0–−0.6", "−0.5–−0.1", "5.5–5.9", "6.0–6.4"]
    assert list(bars.y) == [2, None, 15, 1200]
    assert list(bars.text) == ["2", "", "15", "1,200"]
    assert list(bars.marker.color) == [
        LIGHT_DEPTH_COLORS[1],
        LIGHT_DEPTH_COLORS[1],
        LIGHT_DEPTH_COLORS[1],
        "#c62828",
    ]
    assert figure.layout.yaxis.type == "log"
    assert figure.layout.xaxis.title.text == "Magnitude"
    assert figure.layout.yaxis.title.text == "Events"


def test_magnitude_figure_theme_and_transparent_backgrounds() -> None:
    """The chart colors and transparent backgrounds follow the chosen theme."""
    counts = pd.Series([3, 1], index=[5.5, 6.0])
    light = magnitude_figure(counts, Display())
    dark = magnitude_figure(counts, Display(dark=True))
    for figure, bar_color, highlight, text, grid in (
        (light, LIGHT_DEPTH_COLORS[1], "#c62828", "#5c5c66", "#e4e2dc"),
        (dark, DARK_DEPTH_COLORS[1], "#f0655f", "#a9abb5", "#31343d"),
    ):
        assert list(figure.data[0].marker.color) == [bar_color, highlight]
        assert figure.data[0].textfont.color == text
        assert figure.layout.yaxis.gridcolor == grid
        assert figure.layout.paper_bgcolor == "rgba(0, 0, 0, 0)"
        assert figure.layout.plot_bgcolor == "rgba(0, 0, 0, 0)"


def test_depth_figure_uses_25_km_bins_and_selected_units() -> None:
    """Changing units converts bin centers and width without changing the km bins."""
    counts = depth_counts(pd.DataFrame({"depth_km": [-3.47, 24.9, 25.0]}))
    kilometers = depth_figure(counts)
    miles = depth_figure(counts, Display(units="mi"))
    assert list(kilometers.data[0].x) == [-12.5, 12.5, 37.5]
    assert list(kilometers.data[0].y) == [1, 1, 1]
    assert kilometers.data[0].width == pytest.approx(22.5)
    assert list(miles.data[0].x) == pytest.approx([-12.5 * 0.621371, 12.5 * 0.621371, 37.5 * 0.621371])
    assert miles.data[0].width == pytest.approx(22.5 * 0.621371)
    assert kilometers.layout.xaxis.title.text == "Depth (km)"
    assert miles.layout.xaxis.title.text == "Depth (mi)"
    assert miles.layout.yaxis.type == "linear"


def test_depth_figure_theme_and_empty_input(events: pd.DataFrame) -> None:
    """Depth bars use the theme palette and empty counts make an empty chart."""
    counts = depth_counts(events.iloc[:0])
    for display, color in (
        (Display(), LIGHT_DEPTH_COLORS[1]),
        (Display(dark=True), DARK_DEPTH_COLORS[1]),
    ):
        figure = depth_figure(counts, display)
        assert len(figure.data[0].x) == len(figure.data[0].y) == 0
        assert figure.data[0].marker.color == color
        assert figure.layout.xaxis.title.text == "Depth (km)"
        assert figure.layout.paper_bgcolor == "rgba(0, 0, 0, 0)"


def test_magnitude_figure_empty_input(events: pd.DataFrame) -> None:
    """An empty magnitude distribution returns a valid empty logarithmic chart."""
    figure = magnitude_figure(magnitude_counts(events.iloc[:0]))
    assert len(figure.data[0].x) == len(figure.data[0].y) == 0
    assert figure.layout.yaxis.type == "log"


def test_dots_match_events(events: pd.DataFrame) -> None:
    """Every event is a dot with its own id and position, the smallest on top."""
    dots = map_figure(events, WORLD).data[1]
    magnitudes = events.set_index("id")["mag"]
    assert len(dots.customdata) == 12
    assert magnitudes[list(dots.customdata)].is_monotonic_decreasing
    position = dict(zip(dots.customdata, zip(dots.lat, dots.lon)))
    # One event on each side of longitude 180, both with their original longitude.
    assert position["e01"] == (51.8, 179.0)
    assert position["e09"] == (-24.0, -178.0)


def test_hover_text(events: pd.DataFrame) -> None:
    """Hovering shows the place, the time in UTC, the magnitude and the depth."""
    dots = map_figure(events, WORLD).data[1]
    text = dict(zip(dots.customdata, dots.text))
    assert text["e08"] == (
        "100 km E of Sendai, Japan<br>3 May 2025, 23:59 UTC<br>Magnitude 4.5, depth 40.0 km"
    )


def test_depth_colors() -> None:
    """Depths of exactly 70 and 300 km belong to the deeper band."""
    depths = pd.Series([-3.0, 69.9, 70.0, 299.9, 300.0, 650.0])
    for dark, palette in ((False, LIGHT_DEPTH_COLORS), (True, DARK_DEPTH_COLORS)):
        shallow, middle, deep = palette
        expected = [shallow, shallow, middle, middle, deep, deep]
        # The bands are the same in miles.
        assert list(depth_colors(depths, Display(dark=dark, units="mi"))) == expected


def test_depth_labels() -> None:
    """The limits of the bands are converted to the chosen units."""
    assert depth_labels(Display()) == ("under 70 km", "70–300 km", "300 km and deeper")
    assert depth_labels(Display(units="mi")) == ("under 43 mi", "43–186 mi", "186 mi and deeper")


def test_dot_size() -> None:
    """Size grows with magnitude, and weak events keep a visible size."""
    assert list(dot_size(pd.Series([-2.0, 2.5, 4.5, 6.0, 7.0, 7.4]))) == [5, 5, 8, 20, 30, 30]


@pytest.mark.parametrize("region", AREAS)
def test_view_follows_region(events: pd.DataFrame, region: str) -> None:
    """Each region has its own view, which stays until the region changes."""
    layout = map_figure(events, region).layout
    assert layout.map.center.to_plotly_json() == VIEWS[region]["center"]
    assert layout.map.zoom == VIEWS[region]["zoom"]
    assert layout.uirevision == region


def test_highlight(events: pd.DataFrame) -> None:
    """The highlight is a larger dot beneath the selected event."""
    event = events.loc[events["id"] == "e06"].iloc[0]
    highlight = map_figure(events, WORLD, event).data[0]
    assert (highlight.lat, highlight.lon) == ((-30.0,), (-177.0,))
    assert highlight.marker.size > dot_size(6.0)
    assert len(highlight_trace(None).lat) == 0


def test_hover_text_follows_display(events: pd.DataFrame) -> None:
    """The time and depth follow the settings, but the place keeps its kilometers."""
    dots = map_figure(events, WORLD, None, Display(timezone="Europe/Prague", units="mi")).data[1]
    assert dict(zip(dots.customdata, dots.text))["e08"] == (
        "100 km E of Sendai, Japan<br>4 May 2025, 01:59 (Prague)"
        "<br>Magnitude 4.5, depth 24.9 mi"
    )


def test_theme(events: pd.DataFrame) -> None:
    """Each theme has its own map, dot colors and highlight."""
    event = events.iloc[0]
    light, dark = (map_figure(events, WORLD, event, Display(dark=dark)) for dark in (False, True))
    assert light.layout.map.style == "carto-positron"
    assert dark.layout.map.style == "carto-darkmatter"
    assert set(light.data[1].marker.color) <= set(LIGHT_DEPTH_COLORS)
    assert set(dark.data[1].marker.color) <= set(DARK_DEPTH_COLORS)
    assert light.data[0].marker.color != dark.data[0].marker.color


def test_empty_table(events: pd.DataFrame) -> None:
    """A table without events gives a map without dots."""
    highlight, dots = map_figure(events.iloc[:0], WORLD).data
    assert len(highlight.lat) == len(dots.lat) == 0


def test_daily_figure_counts_average_and_strong_markers(events: pd.DataFrame) -> None:
    """Daily bars retain quiet UTC days, show the rolling mean and mark strong events."""
    counts = daily_counts(events, date(2025, 4, 30), date(2025, 5, 7))
    average = rolling_average(counts)
    strong = events.loc[events["mag"] >= 6]
    figure = daily_figure(counts, average, strong)
    bars, average_line, markers = figure.data

    assert list(bars.y) == [0, 2, 4, 2, 0, 0, 4, 0]
    assert len(bars.x) == len(counts)
    assert pd.Timestamp(bars.x[0]).tz_convert("UTC") == counts.index[0]
    assert list(average_line.x) == list(bars.x)
    assert pd.isna(average_line.y[:6]).all()
    assert list(average_line.y[6:]) == pytest.approx([12 / 7, 12 / 7])
    assert len(markers.x) == len(strong) == 2
    assert markers.marker.symbol == "triangle-up"
    assert markers.marker.color == "#c62828"
    assert all(
        pd.Timestamp(day).tz_localize("UTC") in counts.index for day in markers.x
    )


def test_daily_figure_stacks_multiple_strong_events_on_one_day(events: pd.DataFrame) -> None:
    """Strong events sharing a UTC day occupy separate marker positions."""
    counts = daily_counts(events, date(2025, 4, 30), date(2025, 5, 7))
    strong = events.loc[events["mag"] >= 6].copy()
    strong["time_utc"] = pd.Timestamp("2025-05-02 12:00", tz="UTC")
    markers = daily_figure(counts, rolling_average(counts), strong).data[2]
    assert len(markers.x) == 2
    assert markers.x[0] == markers.x[1]
    assert markers.y[0] != markers.y[1]


def test_magnitude_time_figure_uses_scattergl_and_highlights_strong_events(
    events: pd.DataFrame,
) -> None:
    """Every event is plotted once and magnitude 6+ points use the highlight color."""
    ordinary, strong = magnitude_time_figure(events).data
    assert isinstance(ordinary, go.Scattergl)
    assert isinstance(strong, go.Scattergl)
    assert len(ordinary.x) + len(strong.x) == len(events)
    assert all(magnitude < 6 for magnitude in ordinary.y)
    assert all(magnitude >= 6 for magnitude in strong.y)
    assert ordinary.marker.color == LIGHT_DEPTH_COLORS[0]
    assert strong.marker.color == "#c62828"
    hover = dict(zip(ordinary.text, ordinary.x))
    e08_text = "100 km E of Sendai, Japan<br>3 May 2025, 23:59 UTC<br>Magnitude 4.5"
    assert e08_text in hover
    assert pd.Timestamp(hover[e08_text]).tz_localize("UTC") == events.loc[
        events["id"] == "e08", "time_utc"
    ].iloc[0]
    assert any(
        "Kermadec Islands region" in text
        and "2 May 2025, 08:00 UTC" in text
        and "Magnitude 6.0" in text
        for text in strong.text
    )


def test_magnitude_time_hover_follows_timezone_without_changing_utc_coordinates(
    events: pd.DataFrame,
) -> None:
    """Hover times follow display settings while event x-coordinates remain in UTC."""
    utc = magnitude_time_figure(events, Display())
    prague = magnitude_time_figure(events, Display(timezone="Europe/Prague"))
    utc_text = next(text for text in utc.data[0].text if "100 km E of Sendai, Japan" in text)
    prague_text = next(text for text in prague.data[0].text if "100 km E of Sendai, Japan" in text)
    assert "3 May 2025, 23:59 UTC" in utc_text
    assert "4 May 2025, 01:59 (Prague)" in prague_text
    assert list(utc.data[0].x) == list(prague.data[0].x)
    assert pd.Timestamp(utc.data[0].x[0]).tz_localize("UTC") == events[
        "time_utc"
    ].iloc[0]


def test_energy_figure_is_a_cumulative_percentage_step_line(events: pd.DataFrame) -> None:
    """The energy chart uses cumulative output and fixes its axis to 0–100 percent."""
    energy = cumulative_energy(events)
    figure = energy_figure(energy)
    (line,) = figure.data
    assert line.line.shape == "hv"
    assert line.y[0] == energy["share"].iloc[0]
    assert line.y[-1] == pytest.approx(1)
    assert figure.layout.yaxis.range == (0, 1)
    assert figure.layout.yaxis.tickformat == ".0%"
    assert figure.layout.yaxis.dtick == 0.25
    assert pd.Timestamp(line.x[0]).tz_localize("UTC") == energy["time_utc"].iloc[0]


def test_energy_hover_follows_timezone_without_changing_utc_coordinates(
    events: pd.DataFrame,
) -> None:
    """Energy hover timestamps are local, but its plotted event dates remain UTC."""
    energy = cumulative_energy(events)
    utc = energy_figure(energy, Display())
    prague = energy_figure(energy, Display(timezone="Europe/Prague"))
    utc_index = energy.index[energy["time_utc"] == pd.Timestamp("2025-05-03 23:59:59.900", tz="UTC")][0]
    assert "3 May 2025, 23:59 UTC" in utc.data[0].text[utc_index]
    assert "4 May 2025, 01:59 (Prague)" in prague.data[0].text[utc_index]
    assert pd.Timestamp(utc.data[0].x[utc_index]).tz_localize("UTC") == energy[
        "time_utc"
    ].iloc[utc_index]
    assert pd.Timestamp(prague.data[0].x[utc_index]).tz_localize("UTC") == energy[
        "time_utc"
    ].iloc[utc_index]


def test_time_figures_handle_empty_input_and_both_themes(events: pd.DataFrame) -> None:
    """Empty chart inputs remain valid and their series follow both themes."""
    empty_events = events.iloc[:0]
    counts = daily_counts(empty_events)
    average = rolling_average(counts)
    energy = cumulative_energy(empty_events)

    for display, bar_color, marker_color, line_color in (
        (Display(), LIGHT_DEPTH_COLORS[1], "#c62828", "#c62828"),
        (Display(dark=True), DARK_DEPTH_COLORS[1], "#f0655f", "#f0655f"),
    ):
        daily = daily_figure(counts, average, empty_events, display)
        assert all(len(trace.x) == 0 for trace in daily.data)
        assert daily.data[0].marker.color == bar_color
        assert daily.data[2].marker.color == marker_color

        magnitude = magnitude_time_figure(empty_events, display)
        assert all(isinstance(trace, go.Scattergl) and len(trace.x) == 0 for trace in magnitude.data)
        assert magnitude.data[1].marker.color == marker_color

        cumulative = energy_figure(energy, display)
        assert len(cumulative.data[0].x) == len(cumulative.data[0].y) == 0
        assert cumulative.data[0].line.color == line_color
        assert cumulative.layout.yaxis.range == (0, 1)
