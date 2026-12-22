# Plot type: maps

Primary product: geospatial field maps with optional overlays.

## Fill

- Input: 2D horizontal field (after sel/isel).
- Colormap from [metadata-and-colormaps.md](../metadata-and-colormaps.md).
- Grid prep from [grids-and-yin-yang.md](../grids-and-yin-yang.md).

## Isolines

- Geometry: `aether.isolines(da, levels, simplify=...)`.
- Typical: MSLP, GZ, height contours over temperature fill.
- Style: line color/width; label optional (mpl `clabel` later).

## Wind barbs

- Geometry: `aether.barbs(uu=..., vv=..., stride=...)`.
- Never plot raw grid-relative UV on geographic axes without aether conversion.
- Stride default 8; denser for regional zoom.

## Extrema

- `aether.extrema` → H/L markers for PN/GZ style maps.

## Particle stream (experimental, M9)

Steady matplotlib `streamplot` MVP (not Windy/WebGL particles):

```yaml
experimental: true
overlays:
  - type: stream
    u: UU
    v: VV
    density: 1.2
```

Limits:

- Requires `experimental: true` on the PlotSpec (otherwise `ValueError`).
- Matplotlib only; HV warns and skips `stream`.
- Regular 1-D lat/lon mesh in `mode=geo` only — skipped (with warning) on U-dual
  panels and 2-D lon/lat coords.
- Not a particle animation; density/color are aesthetic knobs only.

## Geographic extent

Zoom the map to a lon/lat box via PlotSpec `extent`:

```yaml
extent: Canada          # named preset
# or
extent: [-80, -57, 44.5, 63]   # [lon0, lon1, lat0, lat1]
```

```python
cv.plot(da, {"kind": "map", "extent": "quebec"})
cv.list_extents()  # canonical names
```

**Presets:** `global`, `north_america`, `canada`, `quebec`, `ontario`,
`british_columbia`, `prairies`, `atlantic`, `east`, `west`, `arctic`,
`us_contiguous`. Aliases: `NA`, `bc`, `QC`, `globe`, `conus`, …

Application follows **aether.viz**: always set extent in `PlateCarree` so the
same geographic box works for any cartopy projection (Lambert, polar stereo,
…). See `boreal.plots.extents.apply_extent`.

`extent` is a *view* zoom — distinct from U-grid `subgrid` (`yin`/`yang`/`both`).

## Diff / triptych

Optional kind or overlay mode for ref | got | diff (postproc harness pattern).
Useful for science QA; secondary to operational maps.

## Acceptance examples

1. TT 850 hPa GDPS-like field, GeoMet cmap, coasts, title with units.
2. Same + GZ isolines.
3. UV barbs over WSPEED fill.
4. U-grid with `subgrid=yin|yang|both` (dual-panel for `both`; no silent Canada heuristic).
5. `extent: Canada` (or `quebec` / `bc`) zooms the same field on PlateCarree or Lambert.
