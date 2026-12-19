"""Tests for downloading, caching and cleaning the dataset."""

import logging
from collections.abc import Callable
from http.client import IncompleteRead
from pathlib import Path
from urllib.error import URLError

import pandas as pd
import pytest

from quakes.data import loader
from quakes.data.loader import DataUnavailableError, load_events, region_from_place

Download = Callable[[str, Path], None]
OLDER_NAME = "earthquakes_180d-00000000.csv"


class FakeDownload:
    """Writes fixed content instead of using the network, and counts its calls."""

    def __init__(self, content: bytes) -> None:
        """Store the content to write."""
        self.content = content
        self.calls = 0

    def __call__(self, url: str, path: Path) -> None:
        """Write the content to the path."""
        self.calls += 1
        path.write_bytes(self.content)


def no_network(url: str, path: Path) -> None:
    """Fail before anything is written."""
    raise URLError("no network")


def interrupted(url: str, path: Path) -> None:
    """Fail after part of the file is written."""
    path.write_bytes(b"id,mag,pl")
    raise IncompleteRead(b"id,mag,pl")


def test_downloads_only_when_missing(tmp_path: Path, events_csv: Path) -> None:
    """The first load downloads the file and the second one reuses it."""
    fake = FakeDownload(events_csv.read_bytes())
    cache_dir = tmp_path / "data" / "cache"
    first = load_events(cache_dir, fake)
    second = load_events(cache_dir, fake)
    assert fake.calls == 1
    assert [path.name for path in cache_dir.iterdir()] == [loader.CACHE_NAME]
    pd.testing.assert_frame_equal(first, second)


@pytest.mark.parametrize(
    "download", [no_network, interrupted, FakeDownload(b"<html>error</html>"), FakeDownload(b"")]
)
def test_failure_without_cache_is_a_clear_error(tmp_path: Path, download: Download) -> None:
    """Without any cached file, a failed download names the URL and the cache file."""
    with pytest.raises(DataUnavailableError) as error:
        load_events(tmp_path, download)
    assert loader.DATASET_URL in str(error.value)
    assert str(tmp_path / loader.CACHE_NAME) in str(error.value)
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "download", [no_network, interrupted, FakeDownload(b"<html>error</html>"), FakeDownload(b"")]
)
def test_failure_keeps_and_uses_older_file(
    tmp_path: Path, events_csv: Path, caplog: pytest.LogCaptureFixture, download: Download
) -> None:
    """A failed download leaves the older file untouched and loads it."""
    older = tmp_path / OLDER_NAME
    older.write_bytes(events_csv.read_bytes())
    with caplog.at_level(logging.WARNING):
        events = load_events(tmp_path, download)
    assert len(events) == 12
    assert list(tmp_path.iterdir()) == [older]
    assert older.read_bytes() == events_csv.read_bytes()
    assert str(older) in caplog.text


def test_success_replaces_older_file(tmp_path: Path, events_csv: Path) -> None:
    """The older file is deleted once the new one is saved."""
    (tmp_path / OLDER_NAME).write_text("old")
    load_events(tmp_path, FakeDownload(events_csv.read_bytes()))
    assert [path.name for path in tmp_path.iterdir()] == [loader.CACHE_NAME]


def test_unreadable_cache_is_reported_not_deleted(tmp_path: Path) -> None:
    """A damaged cached file gives a clear error and stays on disk."""
    cached = tmp_path / loader.CACHE_NAME
    cached.write_text("damaged")
    with pytest.raises(DataUnavailableError, match="Could not read"):
        load_events(tmp_path, no_network)
    assert cached.read_text() == "damaged"


@pytest.mark.parametrize(
    ("place", "region"),
    [
        ("7 km NW of The Geysers, CA", "California"),
        ("30 km E of Mina, NV", "Nevada"),
        ("9 km W of Delta, B.C., MX", "Mexico"),
        ("64 km WNW of Beluga, Alaska", "Alaska"),
        ("south of the Fiji Islands", "south of the Fiji Islands"),
        ("Kermadec Islands region", "Kermadec Islands"),
    ],
)
def test_region_from_place(place: str, region: str) -> None:
    """The region is the cleaned text after the last comma."""
    assert region_from_place(place) == region


def test_events_are_clean(events: pd.DataFrame) -> None:
    """Every event has a region, times are in UTC and the oldest event is first."""
    assert events["region"].str.len().gt(0).all()
    assert str(events["time_utc"].dt.tz) == "UTC"
    assert events["time_utc"].is_monotonic_increasing
