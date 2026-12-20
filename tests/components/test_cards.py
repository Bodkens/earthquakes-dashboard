"""Tests for the cards, the legend and the empty message."""

import pandas as pd
from dash import html

from quakes.components.cards import (
    daily_legend,
    empty_message,
    event_card,
    map_legend,
    region_bars,
    stat_card,
    strongest_table,
    summary_table,
)
from quakes.components.charts import (
    DARK_CHART_COLORS,
    DARK_DEPTH_COLORS,
    LIGHT_CHART_COLORS,
)
from quakes.components.display import Display
from quakes.data.stats import strongest_events, summary, top_regions


def test_stat_card() -> None:
    """A statistic card keeps its label, prominent value and note."""
    card = stat_card("Events", "1,005", "magnitude 4.5 and above")
    assert card.className == "card stat-card"
    assert [child.children for child in card.children] == [
        "Events",
        "1,005",
        "magnitude 4.5 and above",
    ]


def test_stat_card_accepts_emphasized_value() -> None:
    """A caller can emphasize the strongest-event value without page logic here."""
    value = html.Span("M 7.4", className="stat-value-accent")
    card = stat_card("Strongest event", value, "Drake Passage, 2 May 2025")
    assert card.children[1].children.className == "stat-value-accent"


def test_summary_table(events: pd.DataFrame) -> None:
    """The table shows descriptive statistics and labels depth in the chosen units."""
    table = summary_table(summary(events), Display())
    text = str(table)
    for value in (
        "Summary",
        "Standard deviation",
        "Magnitude",
        "Depth (km)",
        "3.89",
        "61.4",
        "6.00",
        "500.0",
    ):
        assert value in text


def test_summary_table_converts_depth_units(events: pd.DataFrame) -> None:
    """Depth values and their heading both follow the selected units."""
    table = summary_table(summary(events), Display(units="mi"))
    assert "Depth (mi)" in str(table)
    assert "310.7" in str(table)


def test_summary_table_handles_single_and_empty_data(events: pd.DataFrame) -> None:
    """Unavailable statistics render as dashes for one event or an empty selection."""
    single = summary_table(summary(events.iloc[:1]), Display())
    single_rows = single.children[1].children[1].children
    assert [cell.children for cell in single_rows[1].children[1:]] == ["–", "–"]

    empty = summary_table(summary(events.iloc[:0]), Display())
    empty_rows = empty.children[1].children[1].children
    assert len(empty_rows) == 7
    assert all(
        cell.children == "–"
        for row in empty_rows
        for cell in row.children[1:]
    )


def test_strongest_table(events: pd.DataFrame) -> None:
    """The table renders the supplied strongest events in their existing order."""
    strongest = strongest_events(events)
    table = strongest_table(strongest, Display())
    headers = table.children[1].children[0].children.children
    assert [header.children for header in headers] == ["Place", "Date", "Depth", "Mag."]
    rows = table.children[1].children[1].children
    assert len(rows) == 7
    assert [cell.children for cell in rows[0].children[:3]] == [
        "Kermadec Islands region",
        "2 May",
        "20 km",
    ]
    assert rows[0].children[3].children.children == "6.0"


def test_strongest_table_follows_display_and_handles_empty(events: pd.DataFrame) -> None:
    """Dates and depths use display settings, and empty input gives no table rows."""
    selected = events.loc[events["id"] == "e08"]
    table = strongest_table(selected, Display(timezone="Europe/Prague", units="mi"))
    row = table.children[1].children[1].children[0]
    assert [cell.children for cell in row.children[:3]] == [
        "100 km E of Sendai, Japan",
        "4 May",
        "25 mi",
    ]
    assert row.children[3].children.children == "4.5"

    empty = strongest_table(events.iloc[:0], Display())
    assert empty.children[1].children[1].children == []


def test_event_card(events: pd.DataFrame) -> None:
    """The card shows every detail of the event and links to its page."""
    card = event_card(events.loc[events["id"] == "e06"].iloc[0])
    text = str(card)
    for value in (
        "M 6.0",
        "Kermadec Islands region",
        "2 May 2025, 08:00",
        "20.0 km",
        "−30.000",
        "−177.000",
    ):
        assert value in text
    assert card.children[-1].href == "https://example.org/e06"


def test_event_card_follows_display(events: pd.DataFrame) -> None:
    """The time names its city, and the depth is in miles."""
    event = events.loc[events["id"] == "e06"].iloc[0]
    text = str(event_card(event, Display(timezone="Europe/Prague", units="mi")))
    for value in ("Time (Prague)", "2 May 2025, 10:00", "12.4 mi"):
        assert value in text


def test_region_bars() -> None:
    """Bars keep the order of the counts and are relative to the largest."""
    bars = region_bars(pd.Series({"Japan": 2000, "Tonga": 500})).children
    labels = [[span.children for span in bar.children[0].children] for bar in bars]
    assert labels == [["Japan", "2,000"], ["Tonga", "500"]]
    widths = [bar.children[1].children.style["width"] for bar in bars]
    assert widths == ["100.0%", "25.0%"]


def test_region_bars_without_events(events: pd.DataFrame) -> None:
    """No events give no bars."""
    assert region_bars(top_regions(events.iloc[:0])).children == []


def test_legend_explains_color_and_size() -> None:
    """The legend names every depth band and magnitude step."""
    text = str(map_legend())
    for label in ("under 70 km", "70–300 km", "300 km and deeper", "4.5", "7+"):
        assert label in text


def test_legend_follows_display() -> None:
    """The legend uses miles and the dot colors of the dark map."""
    text = str(map_legend(Display(dark=True, units="mi")))
    assert "43–186 mi" in text
    assert all(color in text for color in DARK_DEPTH_COLORS)


def test_daily_legend_labels() -> None:
    """The daily chart legend names bars, the rolling average and strong events."""
    legend = daily_legend()
    assert [item.children[1] for item in legend.children] == [
        "events per day",
        "average of the last 7 days",
        "magnitude 6 and above",
    ]


def test_daily_legend_uses_distinct_marker_styles() -> None:
    """Bars, line and high-magnitude events have distinct visual markers."""
    bars, average, strong = (item.children[0] for item in daily_legend().children)
    assert bars.style["borderRadius"] == 2
    assert "borderTop" in average.style
    assert strong.style["clipPath"] == "polygon(50% 0, 0 100%, 100% 100%)"


def test_daily_legend_colors_follow_theme() -> None:
    """Legend bars, average line and strong-event triangles follow the chart theme."""
    for display, colors in (
        (Display(), LIGHT_CHART_COLORS),
        (Display(dark=True), DARK_CHART_COLORS),
    ):
        bars, average, strong = (item.children[0] for item in daily_legend(display).children)
        assert bars.style["background"] == colors["bar"]
        assert average.style["borderTop"] == f"2px solid {colors['text']}"
        assert strong.style["background"] == colors["highlight"]


def test_empty_message() -> None:
    """The message says that no events match."""
    assert "No events match" in str(empty_message())
