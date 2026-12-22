# M4 — HoloViz maps

**Goal:** Same PlotSpec drives an interactive map via `backend="hv"`.

**Depends:** M2 (ideally after M3 for shared grid/meta)  
**Read:** [backends/holoviz.md](../backends/holoviz.md); install HoloViz skills

## In scope

- `boreal.plots.backends.hv` map Image/GeoViews path
- boreal-colormaps HV registration
- `quick_map(..., backend="hv")` notebook display
- Shared `grid.prepare` / `meta.resolve` with M3

## Out of scope

- Full Panel apps (M9)
- Particle stream (M9 bonus)
- Playwright tests

## Agent checklist

- [x] Install skills: `holoviz-skills install --cursor` (from gitignored clone)
- [x] Read panel/hvplot/holoviews/param skills before coding UI bits
- [x] Pixi deps: holoviews, hvplot, geoviews, bokeh (align Snow Explorer pins if possible)
- [x] `backends/hv.py` builds overlay from prepared field
- [x] Colormap name `cmc.*` works in HV
- [x] `subgrid` policy shared with mpl
- [x] Tests: element type / vdims without opening a browser
- [x] Document notebook snippet in notebooks.md

## Acceptance

```python
obj = cv.quick_map(da, backend="hv")
# Jupyter shows interactive map; obj is HoloViews/GeoViews element
```

## Files

`src/boreal/plots/backends/hv.py`, tests, docs/backends/holoviz.md updates if needed
