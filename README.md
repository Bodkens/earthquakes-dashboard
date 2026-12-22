# Earthquakes dashboard

A web dashboard for exploring a fixed snapshot of 20,000 earthquakes recorded between 22 April and 22 June 2025. Filter by date, magnitude and region, then explore event locations, dataset statistics and activity over time. All four pages—Map, Statistics, Time and Settings—are implemented.

It is written in Python with [Plotly Dash](https://dash.plotly.com/) and pandas, and managed with [uv](https://docs.astral.sh/uv/).

![Mockup of the Map page: filter bar, world map, selected event and most active regions](docs/design/map_mockup.png)

*Design mockup of the Map page. The app can differ in small details.*

## Pages

| Page | Address | What it includes |
|---|---|---|
| Map | `/` | Event map, selected-event details and most active regions |
| Statistics | `/statistics` | Summary cards, magnitude and depth distributions, descriptive statistics and strongest events |
| Time | `/time` | Daily activity, magnitude-over-time and cumulative-energy charts |
| Settings | `/settings` | Theme, time zone and depth-unit preferences |

## Getting started

You need [uv](https://docs.astral.sh/uv/getting-started/installation/) and an internet connection. The project requires Python 3.12 or newer. uv uses version 3.13, set in `.python-version`, and can download it if you don't have it.

```bash
git clone https://github.com/Bodkens/earthquakes-dashboard.git
cd earthquakes-dashboard
uv run quakes
```

Then open <http://127.0.0.1:8050>.

The first start installs the dependencies and downloads the dataset. Later starts use the saved copy. The map background always comes from an online service, so it needs a connection even when the data is already saved.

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

- **Continent filters** test event coordinates against generalized land outlines and selected island polygons. The outlines are approximate: coastlines and small islands may not be represented precisely, and nearby ocean points can fall inside an outline. Offshore events outside the outlines are not assigned to a continent; the app does not search for the nearest continent. Regions that cross the international date line use separate outline parts on either side.

Below magnitude 4.5, events are recorded mainly in the United States. At lower values, the dataset mostly reflects where small earthquakes are measured, so continent counts are less comparable.

Negative magnitudes are not errors. The scale is logarithmic, so very small earthquakes fall below 0.

### Map (`/`)

- Each earthquake is a dot. Dot size represents magnitude; color represents depth in three bands: under 70 km, 70–300 km, and 300 km and deeper. The legend and depth values follow the selected depth unit.
- Hover over a dot to see its place, time, magnitude and depth. Click it to show the event's details and a link to its USGS page.
- The strongest matching event is selected when the page first loads and after filters change. A map click selects a different event; changing only display settings keeps that selection.
- **Most active regions** lists up to six place-derived region names and their counts for the current filters.

Changing the region moves the map to that region. Other filter changes keep the current map position and zoom. If nothing matches, the page shows "No events match" instead of the map content.

### Statistics (`/statistics`)

All statistics use the same event selection as the filter bar. The page contains:

- Four cards: event count, median magnitude, strongest event and median depth.
- A magnitude distribution in half-magnitude bins, on a logarithmic count axis; bins for magnitude 6 and above are highlighted.
- A depth distribution in 25-km bins, converted to miles when Miles is selected.
- A descriptive statistics table for magnitude and depth: mean, standard deviation, minimum, quartiles, median and maximum.
- A table of up to seven strongest events, ordered by magnitude with earlier events first when magnitudes tie.

Dates and depths in the strongest-events table follow the selected time zone and depth unit. Theme colors follow the selected theme. If no events match, the page displays the shared "No events match" message instead of cards and charts.

See the [Statistics page mockup](docs/design/statistics_mockup.png).

### Time (`/time`)

All cards and charts use the same filtered events. The page shows:

- Cards for average earthquakes per day, the busiest UTC day and the number of magnitude 6+ events.
- Daily event counts, a trailing seven-day rolling average (shown once seven days are available), and red triangle markers for magnitude 6+ events. Quiet days are retained across the selected date range.
- One point per event in the magnitude-over-time chart; magnitude 6+ points are highlighted.
- Cumulative earthquake-energy share over time, calculated from magnitude-derived energy. The chart identifies the strongest event and its share of total energy.

Daily aggregation and chart date coordinates use UTC. Event timestamps shown on chart hover follow the selected time zone. If no events match, the page displays "No events match" instead of cards and charts.

See the [Time page mockup](docs/design/time_mockup.png).

### Settings (`/settings`)

| Setting | Options | Default |
|---|---|---|
| Theme | System, Light, Dark | System, which follows your device |
| Time zone | UTC, My local time | UTC |
| Depth units | Kilometers, Miles | Kilometers |

Changes apply immediately and are saved in this browser, so they survive a reload. "Reset to defaults" restores the settings without changing the filters. The local time zone is detected by the browser.

The time zone changes displayed timestamps, not filter dates or daily aggregation; those remain UTC. Units change depths, but place descriptions such as "142 km W of Neiafu, Tonga" retain the kilometers used by USGS.

See the [Settings page mockup](docs/design/settings_mockup.png). The shared controls are shown in the [filter-bar mockup](docs/design/filter_bar_mockup.png).

## How it works

### Overview

The server keeps all events in memory. The browser keeps the filter values and settings, and sends them to the server when they change. The server then selects the matching events and returns updated parts of the page.

```mermaid
flowchart LR
    HF[(Hugging Face CSV)] -->|first start| loader[loader.py]
    loader <--> cache[(data/cache)]
    loader -->|clean table| repo[DataRepository]
    controls[Filter controls] --> filters[filters store]
    filters --> callback[Page callbacks]
    settings[Settings controls] --> saved[settings store]
    saved --> theme[theme.js]
    theme --> display[display store]
    display --> callback
    repo -->|select filtered events| callback
    callback --> calculations[stats.py]
    calculations --> callback
    callback --> components[Cards and charts]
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

### 3. Filtering events and calculating statistics

`Filters.from_store()` turns the shared filter store into a `Filters` value. `DataRepository.select(filters)` applies the inclusive UTC date range, minimum magnitude and selected region, then returns a new table. `World` includes all coordinates; a continent selection calls `region_mask()` in `data/filters.py`, which tests longitude and latitude against the generalized continent outlines. The repository applies this mask but does not contain the outline definitions. `get_event(event_id)` looks up an event selected on the map.

The continent outlines are deliberately compact approximations, not detailed coastline data. Some coastlines and islands are simplified or omitted. An event outside an outline is not assigned to a continent by nearest-land distance, though a coarse outline may include nearby ocean coordinates. Date-line-spanning areas use separate polygon parts for longitudes on either side of ±180°.

`data/stats.py` contains calculations shared by pages. The event-based functions handle empty selections; `rolling_average()` also handles an empty daily-count series:

| Function | Result | Used by |
|---|---|---|
| `summary` | Count, mean, standard deviation, minimum, quartiles, median and maximum for magnitude and depth | Statistics |
| `magnitude_counts` | Counts in 0.5-magnitude intervals, including empty intervals between observed values | Statistics |
| `depth_counts` | Counts in 25-km intervals, including empty intervals between observed values | Statistics |
| `strongest_events` | Up to seven events by descending magnitude; earlier events come first when tied | Statistics |
| `strongest_event` | The largest-magnitude event; the earliest event is returned when magnitudes tie | Map, Time, Settings |
| `top_regions` | Up to six place-derived region names ordered by event count | Map |
| `daily_counts` | Events per UTC day, including quiet days; optional start and end dates retain quiet endpoints | Time |
| `rolling_average` | Trailing daily mean, seven days by default; incomplete windows are missing | Time |
| `cumulative_energy` | Time-ordered energy in joules and cumulative share from 0 to 1 | Time |

Energy is estimated from magnitude as `E = 10^(1.5 M + 4.8)` joules. One magnitude step represents about 32 times more energy. The Time page uses the `cumulative_energy()` output for its chart and strongest-event share rather than repeating the energy calculation.

The loader derives the `region` text used by `top_regions()` from the end of each event's place description. This place-name grouping is separate from the coordinate-based continent filter.

### 4. From a filter change to an updated page

In Dash, a callback is a Python function that runs when one of its inputs changes. A `dcc.Store` is a component that holds data in the browser. Together they connect the filter bar to the pages:

```mermaid
sequenceDiagram
    actor User
    participant Bar as Filter bar
    participant Filters as filters store
    participant Page as Page callback
    participant Repo as DataRepository
    participant Settings as Settings page
    participant Saved as settings store
    participant Theme as theme.js
    participant Display as display store
    User->>Bar: Changes a filter
    Bar->>Filters: store_filters()
    Filters->>Page: New filter values
    Page->>Repo: select(filters)
    Repo-->>Page: Matching events
    Page-->>User: Updated page
    User->>Settings: Changes display settings
    Settings->>Saved: Save choices
    Saved->>Theme: Resolve theme and local time zone
    Theme->>Display: Update resolved settings
    Display->>Page: Resolved theme, time zone and units
    Page-->>User: Updated formatting and charts
```

The event count in the filter bar also updates from the filter store. Map, Statistics and Time callbacks read the filters and resolved display settings from their stores, select events from the repository and render the result. Statistics and Time derive all cards and charts from one selection in each callback. Pages do not read filter controls directly.

### 5. Selecting an event on the map

Every dot carries the `id` of its event. A click sends it to the server, which looks up the event and returns its details.

The selected event is marked by a larger dot in a contrasting color beneath it. After a click, only this dot is replaced. The other events are not sent again, so selecting stays fast.

If only the display settings change, the clicked event stays selected.

### 6. Display settings

Two stores separate what you chose from what it means on your device:

- **`settings`** holds the choices: `system`, `light` or `dark`; `utc` or `local`; and `km` or `mi`. It is saved in the browser's local storage.
- **`display`** holds the resolved values: dark or light, a time-zone name such as `Europe/Prague`, and depth units.

Only the browser knows the device's theme and local time zone, so `assets/theme.js` resolves those settings and updates the display store. It runs again when the device theme changes while the app is open. It also loads before the page is drawn, so a dark page doesn't start with a light flash.

On the server, pages turn the `display` store into a `Display` object. `components/display.py` formats event timestamps and converts depths; filter dates and daily aggregation remain in UTC. Missing or invalid settings fall back to safe defaults.

Page colors are CSS variables with light and dark values. Plotly cannot read those variables, so chart colors are defined separately in `components/charts.py`. Reusable cards and legends live in `components/cards.py`; the Plotly map and distribution/time figures live in `components/charts.py`.

## Project structure

```
src/quakes/
  app.py              startup, the frame around the pages, filter callbacks
  pages/              one module per page: layout and callbacks
    earthquakes.py    Map page
    statistics.py     Statistics page
    time_view.py      Time page
    settings.py       Settings page
  components/         reusable parts of the pages
    filter_bar.py     filter bar and its default values
    display.py        theme, time zone and depth units; text formatting
    cards.py          event and statistic cards, tables, legends, empty state
    charts.py         map, distribution and time figures; chart colors
  assets/
    style.css         shared styles and light/dark theme variables
    theme.js          applies theme and resolves browser display settings
  data/               data access, no user interface
    loader.py         download, cache and cleaning
    filters.py        filter values and approximate continent outlines
    repository.py     all events in memory, filtered selection
    stats.py          shared summary, distribution and time calculations
tests/
  components/         tests for reusable components and chart figures
  data/               tests for loading, filtering, repository and statistics
  pages/              tests for each page and its callbacks
  conftest.py         shared sample data and Dash fixtures
docs/design/          Map, Statistics, Time, Settings and filter-bar mockups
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

Tests never use the network. They run on a sample of 12 events chosen for edge cases. Page tests cover filtering, display settings, empty states and chart data. `test_full_dataset.py` also compares the downloaded snapshot with expected counts and statistics; it is skipped until the dataset is available in the cache.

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
