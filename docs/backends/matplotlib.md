# Matplotlib backend

Static / batch backend (`backend="mpl"`). No dedicated matplotlib Agent Skill —
this document is the convention source.

## Stack

- matplotlib ≥ 3.8
- cartopy for projected maps (align with aether.viz basemap helpers)
- boreal-colormaps `.mpl` / `.norm`
- aether CSR geometry → `LineCollection` / custom barb drawing

## Figure lifecycle

1. Create Figure/Axes (or GridSpec for compose).
2. Draw basemap (coastlines, optional features).
3. `pcolormesh` / `contourf` with cmap+norm.
4. Overlays (isolines, barbs, extrema markers).
5. Colorbar, title, optional gridlines.
6. Return `Figure`; caller or `savefig` block persists.

Batch: **one Figure per job**, Agg backend in workers (`matplotlib.use("Agg")` in
worker entry only).

## Map drawing rules

| Topic | Rule |
|-------|------|
| Shading | Prefer `pcolormesh` with correct cell edges when bounds exist; else centers |
| Norm | Discrete cmaps → `BoundaryNorm` |
| Coastlines | On by default; 50m/110m resolution selectable later |
| Colorbar | Fraction/pad opinionated; label = units |
| DPI | Default 150 for products; 100 for quick |

Reuse patterns from `aether.viz.basemap` / `geo_mesh` rather than forking CRS logic.

Named / explicit `extent` → `boreal.plots.extents.apply_extent` (PlateCarree bbox into
`ax.projection`, same as aether.viz `set_extent`).

## Overlays

| Overlay | Source | Draw |
|---------|--------|------|
| isolines | `aether.isolines` CSR | `LineCollection` in lon/lat |
| barbs | `aether.barbs` | Staff/flag paths or matplotlib barbs at points |
| extrema | `aether.extrema` | Text H/L markers |

## Soundings

- `kind: tephigram` draws a **lightweight skew-T–log-p** (US-style transform) in
  pure matplotlib — no MetPy. Classic UK/CMC tephigram (T vs ln θ) is deferred.
- Hodograph: matplotlib UV plane with speed rings (`spec.rings`) and optional
  color-by-height; `unit` knots or m/s.

## Non-map kinds

Meteogram / spectrum: plain Axes; share style helpers (fonts, spine cleanup).

## Style defaults

- No seaborn required.
- Compressed layout; maps dominate the canvas (minimal whitespace).
- Left-aligned title + gray subtitle; lon/lat axis labels on by default.
- Top-right ECCC bilingual lockup (`brand: true`, see `boreal.plots.branding`).
- Isolines: `simplify` defaults to `0` (higher values collapse regional contours
  into diagonal wrap artifacts); solid black by default.
- French/English labels: use attrs as-is; i18n later if needed.

## Testing

- Image tests optional (tolerance); prefer unit tests on prep + artists count.
- Smoke: save a tiny synthetic TT field PNG in CI when M3 lands.
