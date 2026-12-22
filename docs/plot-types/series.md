# Plot types: meteograms and series

## Meteogram (`kind: meteogram`)

Multi-panel time series at a point: temperature, wind, precip, cloud, etc.

| Key | Meaning |
|-----|---------|
| `point` | `{lon, lat}` |
| `vars` | Ordered list of nomvars / var names |
| `layout` | Vertical stack default |
| `twin_axes` | Optional shared-x twins |

Opinionated variable sets can ship as named presets later (`surface_simple`).

## Point series (`kind: series`)

Single-variable time series — simpler meteogram panel.

## Interactive tap → series (apps, M9)

Pattern from snow-explorer-deploy:

1. Map with tap tool.
2. Convert click to lon/lat.
3. Nearest station or grid column.
4. Update series view (Plotly or HoloViews).

boreal-plots should expose reusable helpers:

```python
cv.apps.map_with_series(ds, var="TT", time_dim="time")  # Panel Viewer
```

## Acceptance

1. Meteogram PNG from surface vars × time.
2. Notebook HV series with lead slider.
3. (M9) Tap updates series without full replot of unrelated views.
