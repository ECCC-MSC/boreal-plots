# Inspiration

This repo has no `inspiration/` tree. Provenance is the suite libraries it wraps, plus the apps and catalogs below. Package name: `boreal-plots` (`boreal.plots`). `import cmcviz` is a deprecation shim. The ledger directory stays `cmc-viz` so existing state files keep working.

## Suite libraries

| Source | What we take |
|--------|----------------|
| boreal-io | `open_fst`, attrs (`fst_nomvar`, CF), yin-yang open/merge. Gallery modes in `boreal.io` are reference only. |
| boreal-io metadata plan | Attr twin contract and history rules (`METADATA_PLAN.md`). |
| aether | Grids A–U, `Regridder`, `from_yin_yang`, `barbs`, `isolines`, `extrema`. Wrap these; do not reimplement them. |
| boreal-colormaps | `get` / `search`. GeoMet is the default origin. SPI and CMC WMS (`cmc-wms`) are alternate origins. See that repo's `docs/INSPIRATION.md`. |
| boreal-stat | Spectral / ZX / reductions for plot hooks. |
| boreal-postproc | Docs style only; `plot_triptych` pattern. |

## Examples / apps

| Source | What we take |
|--------|----------------|
| power_spectrum_prototype | Log-log spectrum UX (I/O via boreal-io / boreal-stat). |
| snow-explorer | Panel viewer, GeoViews tap to series. |
| aether `maps_cli` / `gallery` | CLI and gallery layout ideas. |
| `boreal.io` xarray viz | grtyp routing for native vs geographic. |

## Ops catalog

| Artifact | Upstream | Vendored at |
|----------|----------|-------------|
| `fst_path_patterns.yaml` | `fst-classifier-mojo` | `data/ops/` |
| `all_unique.parquet` | same | `data/ops/` (gitignored or LFS) |
| `PatternsStore` | `fst_classifier_mojo.browse.patterns` | Pattern for `boreal.plots.ops` |

## Agent skills

HoloViz skills (`holoviz-skills/`, gitignored) cover panel, hvplot, holoviews, and param. Matplotlib has no skill pack; conventions are in [backends/matplotlib.md](backends/matplotlib.md). Modular/Mojo skills are not used here.

## Locked defaults

| Topic | Default |
|-------|---------|
| Colormap origin | GeoMet-first (`boreal.colormaps.get`) |
| U-grid `subgrid` | `yin` / `yang` / `both` (default `yin`) |
| Backends | `mpl` and `hv` |
| Ledger | Local JSONL, opt-out env |
