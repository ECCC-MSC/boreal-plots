# HoloViz backend

Interactive backend (`backend="hv"`). Follow installed HoloViz skills
(`panel`, `hvplot`, `holoviews`, `param`) after `holoviz-skills install --cursor`.

GeoViews / datashader / lumen skill dirs are **stubs** — use this doc + Snow
Explorer patterns for geo maps.

## Stack (target pins from Snow Explorer lock)

| Package | Reference pin |
|---------|----------------|
| panel | 1.9.x |
| holoviews | 1.23.x |
| hvplot | 0.12.x |
| bokeh | 3.9.x (`<3.10` with panel-core) |
| geoviews | 1.15.x |
| panel-material-ui | for apps (M9) |

Exact pins: Snow Explorer–aligned in `pyproject.toml` (panel 1.9 / holoviews 1.23 /
geoviews 1.15 / bokeh 3.7–3.9). M4 map path: `boreal.plots.backends.hv.draw_map` →
`gv.QuadMesh` + optional coastline overlay; cmaps via `boreal.colormaps.hv.register_holoviews`.

## When to use what

| Need | Tool |
|------|------|
| Quick xarray map in notebook | `hvplot` geo / Image + tiles |
| Layered overlays, tools, DynamicMap | HoloViews |
| Tap / widgets / multi-view app | Panel `Viewer` + param |
| Large rasters | datashader (later) |

## Map elements

- Raster: `gv.QuadMesh` (M4) / `hv.Image` / `rasterize` as needed.
- Colormap: register via `boreal.colormaps` HV path (`cmc.IDENT`).
- Isolines (M5): `hv.Path` from aether CSR segment tables overlaid on QuadMesh.
- Barbs / extrema (M5): **deferred on HV** — emit `UserWarning`; use
  `backend="mpl"` for those overlays.
- Compose (M6): **deferred on HV** — `cv.compose(..., backend="hv")` raises;
  use mpl for multipanel products.
- Tiles: optional OSM/Esri; default off for operational CMC look (coastline only).

## Panel app architecture (M9)

```text
DataStore (param) → MapView + SeriesView
Map tap → lon/lat → sample_profile nearest → series Curve
```

API: `cv.apps.map_with_series(ds, var="TT")` → `pn.viewable.Viewer`
(`examples/05_tap_series.py`). Chrome uses `panel_material_ui.Page` when
importable, else `pn.Column`. Not a Snow Explorer clone.

Prefer `panel-material-ui` for new apps (HoloViz skill guidance).
Playwright UI smoke is **deferred** (needs browser in CI).

## Notebook display

- Return HoloViews object so Jupyter displays interactively.
- marimo: return the same; see [notebooks.md](../notebooks.md).
- Embedding matplotlib in Panel is allowed for tephigrams if HV port lags
  (`pn.pane.Matplotlib`) — skill: panel `plotting-in-panel`.

## Performance

- Do not load full 4D cubes into Bokeh column data without downsampling.
- DynamicMap + streams for lead/level scrubbing.
- Reuse aether weight files when interactive regrid is required.

## Testing

- Prefer unit tests on element construction (dims, vdims).
- Unit tests construct Viewer / store (no browser). Playwright deferred.
