# Responsibilities

What boreal-plots **owns** vs what stays in sibling projects. When in doubt, wrap — do not fork.

## Owns (boreal-plots)

| Concern | Notes |
|---------|--------|
| Plot UX | `quick_map`, `plot`, `compose`, `batch` |
| PlotSpec schema | dict/YAML normalize, validation, defaults |
| Backend adapters | matplotlib + HoloViz draw paths |
| Layout / compose | 2×2, NxM, shared colorbars where specified |
| Metadata→style bridge | attrs → title/units/cmap/norm (calls boreal-colormaps) |
| Grid policy for viz | `subgrid=yin|yang|both` on U-grids (calls aether / boreal-io) |
| Ops path UX | Query vendored catalog; resolve templates to paths |
| Usage ledger | Local JSONL of API usage |
| Notebook helpers | Display defaults for Jupyter / marimo |
| Opinionated products | Tephigram, hodograph, meteogram, multipanel recipes |
| Galleries / examples | After M9 |

## Does not own

| Concern | Owner |
|---------|--------|
| FST/BURP decode, CF attrs, `open_fst` | **boreal-io** |
| Horizontal/vertical regrid, weights, U stitch | **aether** |
| Barb / isoline / extrema **geometry** | **aether** (`barbs`, `isolines`, `extrema`) |
| Colormap tables (GeoMet CLASS, SPI RGBA) | **boreal-colormaps** |
| Spectral transforms, zonavg, field_stats | **boreal-stat** |
| Spooki-named field plugins | **boreal-postproc** |
| Ops header catalog Mojo pipeline | **fst-classifier-mojo** (we vendor outputs) |
| Full Panel product apps (Snow Explorer) | App repos; boreal-plots provides reusable views |

## Soft boundaries

| Grey area | Rule |
|-----------|------|
| Validation mosaics in boreal-io / aether.viz | Leave as sibling QA tools; boreal-plots is product UX |
| `plot_triptych` (postproc harness) | Pattern OK to copy; do not import test harness |
| Particle stream (Windy-like) | Bonus in boreal-plots M9; may use datashader later |
| Tephigram thermodynamics | Prefer existing libs (e.g. MetPy) behind a boreal-plots facade; CMC units/attrs stay ours |

## Dependency direction

```text
boreal-plots
  ├── boreal-io          (required for FST open + metadata)
  ├── boreal-colormaps   (required for default fills)
  ├── aether          (required for U / regrid / barb+isoline geometry)
  ├── boreal-stat        (optional extra: spectra)
  └── matplotlib | cartopy | holoviews | geoviews | panel | hvplot | …
```

boreal-io / aether / boreal-stat / postproc must **not** import boreal-plots.

## Import rules (future `src/`)

- Do not import `fstpy`, `spookipy`, or `librmn`.
- Do not vendor colormap `.inc` / `.rgba` — depend on `boreal.colormaps`.
- Optional extras: `spectra`, `apps`, `ops` (parquet/polars) as needed at M1.
