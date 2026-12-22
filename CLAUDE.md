# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Earthquake dashboard built with Plotly Dash and managed with `uv`. Start it with `uv run quakes`, run the tests with `uv run pytest`.

## Keep this file current

After changing the app, update this file as part of the same task, before reporting it as done:

- Update what the change made wrong or outdated: the project layout, commands, data rules and test rules. Remove the * from items that now exist.
- Add a rule only if it is not obvious from the code and matters for future work. Do not log changes here; git history does that.
- If nothing here is affected, leave the file as it is.

## Project layout

Items marked * are planned and may not exist yet.

```
src/quakes/
  app.py              create_app(): loads the data, then builds the Dash app; main()
                      also the frame around every page, the filter callbacks
                      and the stores of the display settings
  pages/              one module per page: layout and callbacks
    earthquakes.py    Map page, served at /
    statistics.py     Statistics page
    time_view.py      Time page (not time.py, which is a standard library name)
    settings.py       Settings page
  components/         reusable parts of the pages
    filter_bar.py     filter bar, ids of its controls, default values
    display.py        Display: theme, time zone, units; text of times and depths
    cards.py          cards, map legend and the "No events match" message
    charts.py         Plotly figures, dot colors and sizes
  assets/style.css    styles of the whole app, colors as variables for both themes
  assets/theme.js     applies the theme, resolves the display settings in the browser
  data/               data repository
    loader.py         downloads, caches and cleans the dataset
    filters.py        Filters: dates, minimum magnitude and region
    repository.py     DataRepository, get_repository()
    stats.py          statistics of a table of events
tests/                mirrors the folders in src/quakes/
docs/design/          mockup of each page
data/cache/           downloaded dataset, gitignored
```

- `pages` get data from `data` and pass it to `components`. Components never load data themselves.
- `components` and `data` never import `pages`.
- Dash finds a page through `dash.register_page`. Each page must pass `order`, because `app.py` sorts the navigation by it, and `title`, which `app.py` shows above the filter bar. Pages have no heading of their own. A page without filters passes `show_filters=False`.
- Filters go one way: controls, then the `filters` store, then the pages. Pages read `Input("filters", "data")` and never the controls.
- Display settings also go one way: the Settings page, then the `settings` store (kept in the browser), then `display`, then the pages. Pages read `Input("display", "data")`, build `Display.from_store()` and pass it to the components. Never read `settings` outside the Settings page.
- Write times and depths only with the functions in `display.py`, and take colors from CSS variables. Plotly cannot read those, so figure colors are in `charts.py`, one set per theme.
- `app.py` loads `theme.js` in the page head, so that a dark page never starts light. Dash must not load it a second time.
- A callback in `pages/` that writes a store of `app.py` must read that store as `State`, not `Input`. Otherwise Dash runs it on every page and logs errors about missing components.
- Put a `dcc.Graph(responsive=True)` in a container with a fixed height. Dash sets the graph to 100% of it, so without one the graph can collapse to 0 px.
- Map views are fixed per region in `charts.py`. Never average longitudes: some areas cross longitude 180.
- Callbacks outside `pages/` are registered with `app.callback` inside `create_app()`. Global ones would work only in the first app created, which breaks tests. In `pages/`, use `dash.callback`.

## Data rules

- Pages call `get_repository()` from `quakes.data.repository`, inside callbacks. Never import it from `quakes.app`: that module can run as `__main__`, and importing it would create a second copy.
- `select(filters)` returns a new table. Pass that table to the functions in `stats.py`, which must all accept an empty one.
- Pass the filter dates to `daily_counts(events, start, end)`. Without them, quiet days at the ends of the range are left out.
- `Filters.from_store()` reads the keys `start_date`, `end_date`, `min_magnitude` and `region`. The default is World, magnitude 4.5 and above.
- Continent filtering uses the generalized land and island outlines in `filters.py`, including separate polygons for date-line-spanning islands. Offshore events outside an outline are unassigned; keep region masking centralized in `filters.py`.
- All times in the data are in UTC, and filter dates and daily counts always use UTC days. Only the text of a time follows the chosen time zone.
- The dataset revision is pinned in `loader.py`. Never delete a cached file before its replacement is downloaded and checked. If the download fails, the app uses the older file.

## Tests

```
uv run pytest                                  all tests
uv run pytest tests/data/test_stats.py         one file
uv run pytest -k daily_counts                  tests whose name matches
```

- `tests/` mirrors `src/quakes/`: `src/quakes/data/stats.py` is tested in `tests/data/test_stats.py`. Add or update tests with every change in behavior.
- Tests never use the network. Pass a fake `download` to `load_events()`, as `test_loader.py` does, and use `tmp_path` as the cache folder, never the real `data/cache/`.
- `tests/conftest.py` has four fixtures: `events`, the clean sample table, `events_csv`, the path of its source, `tests/data/events.csv`, `app`, the Dash app running on the sample, and `triggered`, a context for callbacks that read `ctx`, such as `with triggered("display.data"):`.
- The sample has 12 events chosen for edge cases, such as exact magnitude 4.5, the last moment of a day and days without events. Tests depend on its exact counts, so update them when you change it.
- Every function that takes a table of events also needs a test with an empty table: `events.iloc[:0]`.
- `test_full_dataset.py` compares the real data with the numbers in issue #1 and the mockups. It is skipped until `uv run quakes` has downloaded the file, so run the app once before relying on it.
- Tests that need an app use the `app` fixture, which replaces `load_events`. Never call `create_app()` without replacing it. Page modules cannot be imported directly: use the `app` fixture, then `sys.modules["pages.earthquakes"]`.

## Code rules

1. **Few comments.** Write one only when the logic is not straightforward, and explain why, not what.
2. **Docstrings.** Write one for every module, class and function.
3. **Typing.** Always specify the type of every parameter and the return type, including `-> None`.

```python
def top_regions(events: pd.DataFrame, n: int = 6) -> pd.Series:
    """Return the n regions with the most events, largest first."""
    return events["region"].value_counts().head(n)
```
