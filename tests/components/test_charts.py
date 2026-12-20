"""Tests for the map figure."""

import pandas as pd
import pytest

from quakes.components.charts import (
    DARK_DEPTH_COLORS,
    LIGHT_DEPTH_COLORS,
    VIEWS,
    depth_figure,
    depth_colors,
    depth_labels,
    dot_size,
    highlight_trace,
    magnitude_figure,
    map_figure,
)
from quakes.components.display import Display
from quakes.data.filters import AREAS, WORLD
from quakes.data.stats import depth_counts, magnitude_counts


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
