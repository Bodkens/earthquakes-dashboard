"""Tests for the cards, the legend and the empty message."""

import pandas as pd

from quakes.components.cards import empty_message, event_card, map_legend, region_bars
from quakes.components.charts import DARK_DEPTH_COLORS
from quakes.components.display import Display
from quakes.data.stats import top_regions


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


def test_empty_message() -> None:
    """The message says that no events match."""
    assert "No events match" in str(empty_message())
