"""Download the earthquake dataset, cache it on disk and read it into a clean table."""

import logging
import os
import urllib.request
from collections.abc import Callable
from http.client import HTTPException
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)

REVISION = "58cac01364859d90a63666eabff2ff415f8a6c75"
DATASET_URL = (
    "https://huggingface.co/datasets/leorigasaki54/earthquake-events-180d"
    f"/resolve/{REVISION}/earthquakes_180d.csv"
)
CACHE_DIR = Path(__file__).resolve().parents[3] / "data" / "cache"
CACHE_NAME = f"earthquakes_180d-{REVISION[:8]}.csv"
CACHE_PATTERN = "earthquakes_180d-*.csv"
DOWNLOAD_TIMEOUT_SECONDS = 30

COLUMNS = ["id", "mag", "place", "time_utc", "longitude", "latitude", "depth_km", "url"]
REGION_NAMES = {"CA": "California", "NV": "Nevada", "MX": "Mexico"}


class DataUnavailableError(RuntimeError):
    """The dataset can be neither downloaded nor read from the cache."""


def download(url: str, path: Path) -> None:
    """Download a URL to a file."""
    with urllib.request.urlopen(url, timeout=DOWNLOAD_TIMEOUT_SECONDS) as response:
        # Reading in one go raises IncompleteRead if the connection drops;
        # reading in chunks can end early without an error.
        path.write_bytes(response.read())


def region_from_place(place: str) -> str:
    """Return the region named at the end of a USGS place description."""
    region = place.rsplit(",", 1)[-1].strip().removesuffix(" region")
    return REGION_NAMES.get(region, region)


def read_events(path: Path) -> pd.DataFrame:
    """Read a dataset file into a clean table, oldest event first.

    Raises ValueError if the content is not a valid dataset.
    """
    events = pd.read_csv(path, dtype={"id": str})
    missing = [column for column in COLUMNS if column not in events.columns]
    if missing:
        raise ValueError(f"missing columns: {', '.join(missing)}")
    if events.empty:
        raise ValueError("the file has no events")
    if events[COLUMNS].isna().any(axis=None):
        raise ValueError("some events have empty values")
    events["time_utc"] = pd.to_datetime(events["time_utc"], utc=True)
    events["region"] = events["place"].map(region_from_place)
    return events.sort_values("time_utc", ignore_index=True)


def ensure_cached(
    cache_dir: Path = CACHE_DIR, download: Callable[[str, Path], None] = download
) -> Path:
    """Return the cached dataset file, downloading it only if it is missing.

    Files of other revisions are deleted only once the new one is saved. If the
    download fails, the most recent of them is used instead.
    """
    target = cache_dir / CACHE_NAME
    if target.exists():
        return target

    older = sorted(cache_dir.glob(CACHE_PATTERN), key=lambda path: path.stat().st_mtime)
    partial = cache_dir / f"{CACHE_NAME}.{os.getpid()}.part"
    try:
        cache_dir.mkdir(parents=True, exist_ok=True)
        try:
            download(DATASET_URL, partial)
            read_events(partial)
            os.replace(partial, target)
        finally:
            partial.unlink(missing_ok=True)
    except (OSError, HTTPException, ValueError) as error:
        if older:
            logger.warning(
                "Could not download new data from %s (%s). Using the cached file %s.",
                DATASET_URL,
                error,
                older[-1],
            )
            return older[-1]
        raise DataUnavailableError(
            f"Could not download the earthquake dataset.\n"
            f"  URL: {DATASET_URL}\n"
            f"  Cache file: {target}\n"
            f"  Cause: {error!r}\n"
            f"Check the internet connection, or save the CSV as the cache file."
        ) from error

    for path in older:
        path.unlink(missing_ok=True)
    return target


def load_events(
    cache_dir: Path = CACHE_DIR, download: Callable[[str, Path], None] = download
) -> pd.DataFrame:
    """Return the clean table of all events, downloading the dataset if needed."""
    path = ensure_cached(cache_dir, download)
    try:
        return read_events(path)
    except (OSError, ValueError) as error:
        raise DataUnavailableError(
            f"Could not read the cached earthquake dataset.\n"
            f"  Cache file: {path}\n"
            f"  Cause: {error}\n"
            f"Remove the file to download it again."
        ) from error
