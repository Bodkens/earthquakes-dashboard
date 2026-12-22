# Earthquakes dashboard

A web dashboard for exploring 20,000 earthquakes recorded between 22 April and 22 June 2025. You can filter them by date, magnitude and region, see them on a map and open the details of each one.

It is written in Python with [Plotly Dash](https://dash.plotly.com/) and pandas, and managed with [uv](https://docs.astral.sh/uv/).

![Mockup of the Map page: filter bar, world map, selected event and most active regions](docs/design/map_mockup.png)

*Design mockup of the Map page. The app can differ in small details.*

## Status

| Page | Address | Status |
|---|---|---|
| Map | `/` | Available |
| Statistics | `/statistics` | Planned in [#5](https://github.com/Bodkens/earthquakes-dashboard/issues/5), currently a placeholder |
| Time | `/time` | Planned in [#6](https://github.com/Bodkens/earthquakes-dashboard/issues/6), currently a placeholder |
| Settings | `/settings` | Available |

## Getting started

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and an internet connection. The project requires Python 3.12 or newer. uv uses version 3.13, set in `.python-version`, and can download it if you don't have it.

```bash
git clone https://github.com/Bodkens/earthquakes-dashboard.git
cd earthquakes-dashboard
uv run quakes
```

Then open <http://127.0.0.1:8050>.

The first start installs the dependencies and downloads the dataset (3.3 MB). Later starts use the saved copy. The map background always comes from an online service, so it needs a connection even when the data is already saved.

`uv run quakes` starts Dash in debug mode, which is meant for development on your own computer and not for a public server.

In VS Code, the launch configuration "uv: run quakes" starts the app with the debugger.

## Using the dashboard

### Filters

The filter bar is above every page except Settings. Its values are kept when you switch pages and return to the defaults when you reload the browser.

| Filter | Default | Meaning |
|---|---|---|
| From, To | 22 April to 22 June 2025 | Both days are included, as UTC days |
| Minimum magnitude | 4.5 | From −3 to 7 in steps of 0.1. The chosen value is included |
| Region | World | World, Africa, Asia, Europe, North America, South America, Oceania or Antarctica |

An event must meet all the filters. The bar shows how many do: 1,005 with the defaults, and all 20,000 at magnitude −3. **Reset** restores the defaults.

- **Continent filters** use generalized land outlines and representative island polygons. Offshore events outside an outline are not assigned to a continent. The outlines are approximate, especially near coasts and small islands; date-line island groups are represented on both sides.

Below magnitude 4.5, events are recorded mainly in the United States. At lower values, the dataset mostly reflects where small earthquakes are measured, so continent counts aren't comparable.

Negative magnitudes are not errors. The scale is logarithmic, so very small earthquakes fall below 0.

### Map

- **Dots:** size shows magnitude, and color shows depth in three bands: under 70 km, 70–300 km, and 300 km and deeper. Small dots are drawn on top, so that large ones don't cover them.
- **Hover:** shows the place, time, magnitude and depth.
- **Selected event:** shows the details of one event, with a link to its USGS page. Click a dot to select it. At first, and after every filter change, the strongest event is selected.
- **Most active regions:** shows the six regions with the most events for the current filters.

Changing the region moves the map to it. Other filters keep your position and zoom. If nothing matches, the page shows "No events match".

### Statistics (planned)

This page will describe the selected events as a whole:

- number of events, median magnitude, strongest event and median depth
- charts of events by magnitude and by depth
- a summary table with the mean, standard deviation, quartiles and extremes
- a table of the strongest events

See the [mockup](docs/design/statistics_mockup.png) and [issue #5](https://github.com/Bodkens/earthquakes-dashboard/issues/5).

### Time (planned)

This page will show how activity changed over the two months:

- average number of events per day, the busiest day and the number of events of magnitude 6 and above
- events per day with a 7-day average
- the magnitude of every event over time
- the cumulative share of released energy

See the [mockup](docs/design/time_mockup.png) and [issue #6](https://github.com/Bodkens/earthquakes-dashboard/issues/6).

### Settings

| Setting | Options | Default |
|---|---|---|
| Theme | System, Light, Dark | System, which follows your device |
| Time zone | UTC, My local time | UTC |
| Units | Kilometers, Miles | Kilometers |

Changes apply right away and are saved in your browser, so they survive a reload. "Reset to defaults" restores the settings without touching the filters.

The time zone changes only how times are written. Filter dates always use UTC days. Units change depths, but place descriptions such as "142 km W of Neiafu, Tonga" keep the kilometers used by USGS.

## How it works

### Overview

The server keeps all events in memory. The browser keeps the filter values and settings, and sends them to the server when they change. The server then selects the matching events and returns updated parts of the page.

```mermaid
flowchart LR
    HF[(Hugging Face CSV)] -->|first start| loader[loader.py]
    loader <--> cache[(data/cache)]
    loader -->|clean table| repo[DataRepository]
    filters[filters store] --> page[Page callback]
    display[display store] --> page
    repo -->|select| page
    page --> stats[stats.py]
    stats --> page
    page --> components[Cards and charts]
    components --> browser[Browser]
```

### 1. Startup

`uv run quakes` calls `main()` in `src/quakes/app.py`, which calls `create_app()`. That function works in this order:

1. `load_events()` finds or downloads the dataset and returns a clean table.
2. The table goes into one `DataRepository`, shared by all pages.
3. Dash is created and finds the modules in `pages/`. Each one registers its address, name, title and position in the navigation.
4. The frame around the pages is built: navigation, title, filter bar, footer and stores.
5. The callbacks of the frame are registered.

The server accepts requests only after this, so a page never opens without data. If there is no usable data, the program stops with a message that explains the cause.

### 2. Loading and cleaning the data

`data/loader.py` downloads the file from a fixed revision of the dataset, so everyone works with the same data. The start of the revision is part of the file name in `data/cache/`.

- **The file is there:** it is used without a network request.
- **The file is missing:** it is downloaded under a temporary name, checked, and only then given its final name. An interrupted download cannot leave a broken file behind.
- **The download fails:** if a file of an older revision exists, the app uses it and logs a warning. Otherwise it stops.

Files of older revisions are deleted only after the new one is saved.

The check rejects a file that has no events, lacks a required column or has empty values in one. Cleaning then does three things:

1. Reads the times as UTC.
2. Adds a `region` column, because the dataset has none. It is the text after the last comma of the place: "142 km W of Neiafu, Tonga" becomes "Tonga". Without a comma, it is the whole text. A trailing " region" is removed, and CA, NV and MX become California, Nevada and Mexico.
3. Sorts the events from oldest to newest.

The app uses these columns:

| Column | Meaning |
|---|---|
| `id` | USGS identifier of the event |
| `mag` | Magnitude |
| `place` | Description of the location |
| `time_utc` | Time of the event in UTC |
| `longitude`, `latitude` | Position in degrees |
| `depth_km` | Depth in kilometers |
| `url` | USGS page of the event |
| `region` | Added by the app from `place` |

### 3. Selecting events

`DataRepository.select(filters)` returns the events that meet every filter, always as a new table. One page can therefore never change the data seen by another. `get_event(event_id)` returns a single event, which the map uses after a click.

`data/stats.py` calculates from any table of events, including an empty one:

| Function | Result | Used by |
|---|---|---|
| `strongest_event` | Event with the largest magnitude, the earliest if several tie | Map, Settings |
| `top_regions` | Regions with the most events | Map |
| `summary` | Count, mean, deviation, quartiles and extremes | Planned: Statistics |
| `daily_counts` | Events per UTC day, with 0 for quiet days | Planned: Time |
| `cumulative_energy` | Energy of each event and the share released so far | Planned: Time |

Energy is estimated from magnitude as `E = 10^(1.5 M + 4.8)` joules. One step in magnitude means about 32 times more energy.

### 4. From a filter change to an updated page

In Dash, a callback is a Python function that runs when one of its inputs changes. A `dcc.Store` is a component that holds data in the browser. Together they connect the filter bar to the pages:

```mermaid
sequenceDiagram
    actor User
    participant Bar as Filter bar
    participant Store as filters store
    participant Page as Page callback
    participant Repo as DataRepository
    User->>Bar: Changes a filter
    Bar->>Store: store_filters()
    Store->>Page: New values
    Page->>Repo: select(filters)
    Repo-->>Page: Matching events
    Page-->>User: New map and cards
```

The event count in the bar updates from the same store. Values move in one direction only: controls, store, pages. A page never reads the controls, so it doesn't depend on how the filter bar is built.

### 5. Selecting an event on the map

Every dot carries the `id` of its event. A click sends it to the server, which looks up the event and returns its details.

The selected event is marked by a larger dot in a contrasting color beneath it. After a click, only this dot is replaced. The other events are not sent again, so selecting stays fast.

If only the display settings change, the clicked event stays selected.

### 6. Display settings

Two stores separate what you chose from what it means on your device:

- **`settings`** holds the choices, such as "System" or "My local time". It is saved in the browser's local storage.
- **`display`** holds the result: dark or light, a time zone such as `Europe/Prague`, and the units.

Only the browser knows the device's theme and time zone, so a small script, `assets/theme.js`, turns the first into the second. It runs again when the device theme changes while the app is open. It also loads before the page is drawn, so a dark page doesn't start with a light flash.

On the server, pages turn the `display` store into a `Display` object, and `components/display.py` uses it to write times and depths. Missing or invalid values fall back to the defaults.

Page colors are CSS variables with a light and a dark set. Plotly cannot read them, so figure colors are defined separately in `components/charts.py`.

## Project structure

```
src/quakes/
  app.py              startup, the frame around the pages, filter callbacks
  pages/              one module per page: layout and callbacks
    earthquakes.py    Map page
    statistics.py     Statistics page (placeholder)
    time_view.py      Time page (placeholder)
    settings.py       Settings page
  components/         reusable parts of the pages
    filter_bar.py     filter bar and its default values
    display.py        theme, time zone and units; text of times and depths
    cards.py          cards, map legend and the "No events match" message
    charts.py         Plotly figures and their colors
  assets/             stylesheet and theme script
  data/               data access, no user interface
    loader.py         download, cache and cleaning
    filters.py        filter values
    repository.py     all events in memory, selection
    stats.py          calculations
tests/                same folders as src/quakes/
docs/design/          mockup of each page
data/cache/           downloaded dataset, not in git
```

Each layer has one job. Pages get data from `data` and pass it to `components`. Components only draw what they receive, and neither `data` nor `components` knows about the pages.

## Development

```bash
uv run pytest                              # all tests
uv run pytest tests/data/test_stats.py     # one file
uv run pytest -k daily_counts              # tests whose name matches
uv add PACKAGE                             # add a dependency
```

Tests never use the network. They run on a sample of 12 events chosen for edge cases. `test_full_dataset.py` also compares the real dataset with the expected numbers, and is skipped until you have started the app once.

To add a page, create a module in `src/quakes/pages/` that calls `dash.register_page()` with a `path`, `name`, `title` and `order`. It then appears in the navigation. Read `Input("filters", "data")` and `Input("display", "data")` in its callback, and get events from `get_repository().select()`.

The full conventions for code, data and tests are in [CLAUDE.md](CLAUDE.md).

## Troubleshooting

| Problem | Solution |
|---|---|
| "Could not download the earthquake dataset" | Check the connection, or download the CSV from the URL in the message and save it as the cache file named there |
| "Could not read the cached earthquake dataset" | Delete the file named in the message and start again |
| The map has dots but no background | The background comes from an online service. Check the connection |
| Port 8050 is in use | Stop the other program, or start with `PORT=8051 uv run quakes` |

## Data source

The data comes from the [earthquake-events-180d](https://huggingface.co/datasets/leorigasaki54/earthquake-events-180d) dataset on Hugging Face, published under CC0 and based on records of the U.S. Geological Survey (USGS). It is a fixed snapshot, so the dashboard doesn't show new earthquakes.
