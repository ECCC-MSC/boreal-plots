# M3 — Matplotlib maps

**Goal:** `quick_map` / `plot(..., backend="mpl")` draws a metadata-aware filled map and can savefig.

**Depends:** M2  
**Read:** [backends/matplotlib.md](../backends/matplotlib.md),
[grids-and-yin-yang.md](../grids-and-yin-yang.md), [plot-types/maps.md](../plot-types/maps.md)

## In scope

- `boreal.plots.grid.prepare` with `subgrid` policy (`yin` / `yang` / `both` only)
- `boreal.plots.backends.mpl` map fill + coastlines + colorbar + title
- `boreal.plots.quick_map`, `boreal.plots.plot` wired for `kind=map`, `backend=mpl`
- aether dependency for U regrid when needed
- Smoke test PNG on synthetic lon/lat field

## Out of scope

- Isolines/barbs (M5)
- HoloViz (M4)
- Batch fan-out (M6)

## Agent checklist

- [x] Pixi deps: matplotlib, cartopy, aether, boreal-io (dev)
- [x] `grid.prepare` for simple L/latlon fields
- [x] U detection + `yin`/`yang`/`both` paths
- [x] Default `subgrid="yin"`; tests for yin / yang / both (synthetic U OK)
- [x] Colormap/norm applied from `meta.resolve`
- [x] Coastlines default on
- [x] `savefig` from PlotSpec honored
- [x] `quick_map(da)` returns `matplotlib.figure.Figure`
- [x] Unit/smoke tests (Agg backend)
- [x] Skills: none required; follow matplotlib.md

## Acceptance

Synthetic TT-like field plots with GeoMet-style cmap name when attrs present;
title includes units; PNG written via savefig.

## Files

`src/boreal/plots/grid.py`, `backends/mpl.py`, `plots/maps.py`, `__init__.py` exports,
`tests/test_mpl_map.py`
