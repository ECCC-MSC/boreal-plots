# Architecture

boreal-plots turns **boreal-io xarray cubes** + optional **PlotSpec** into figures (matplotlib)
or interactive views (HoloViz / Panel). It does not own I/O, regridding science, or
colormap tables — it orchestrates siblings behind a plotting UX.

## Layer diagram

```mermaid
flowchart TB
  subgraph inputs [Inputs]
    xr["boreal-io xarray cubes"]
    yaml["PlotSpec dict or YAML"]
    ops["vendored ops catalog"]
  end
  subgraph boreal.plots [boreal-plots]
    resolve["ops.resolve paths"]
    meta["metadata + colormap resolve"]
    grid["grid prep via aether"]
    spec["PlotSpec normalize"]
    compose["compose / layout"]
    batch["batch fan-out m times n"]
    ledger["usage ledger"]
    mpl["matplotlib backend"]
    hv["holoviz backend"]
  end
  subgraph deps [Suite deps]
    boreal.io["boreal-io"]
    aether["aether barbs isolines regrid"]
    cmaps["boreal-colormaps"]
    cstat["boreal-stat spectra"]
  end
  xr --> meta
  yaml --> spec
  ops --> resolve
  resolve --> boreal.io
  meta --> cmaps
  grid --> aether
  spec --> compose
  compose --> batch
  batch --> mpl
  batch --> hv
  mpl --> ledger
  hv --> ledger
  cstat --> hv
  cstat --> mpl
```

## Layers (responsibilities inside boreal-plots)

| Layer | Module (planned) | Job |
|-------|------------------|-----|
| Ops resolve | `boreal.plots.ops` | Suite/product/run/lead → FST paths; open via boreal-io |
| Metadata | `boreal.plots.meta` | Read `fst_nomvar`, units, titles; pick colormap |
| Grid prep | `boreal.plots.grid` | `subgrid` policy; call aether regrid / U split |
| Spec | `boreal.plots.spec` | Normalize dict/YAML → `PlotSpec` |
| Compose | `boreal.plots.compose` | Multipanel from list of specs |
| Batch | `boreal.plots.batch` | Cartesian product over dims; parallel workers |
| Backends | `boreal.plots.backends.mpl` / `.hv` | Draw + return handles |
| Ledger | `boreal.plots.ledger` | Append JSONL usage events |
| Plot kinds | `boreal.plots.plots.*` | Map / sounding / series / spectra builders |

## Backend contract

Both backends accept the same normalized `PlotSpec` + prepared `xr.DataArray` /
`Dataset` slices.

| Concern | Matplotlib | HoloViz |
|---------|------------|---------|
| Primary use | Batch PNG/PDF, publication | Notebooks, apps, hover |
| Return | `matplotlib.figure.Figure` (or Axes) | HoloViews element / Panel viewable |
| Maps | cartopy / aether.viz basemap patterns | GeoViews / hvplot geo + tiles |
| Overlays | PathCollection / LineCollection from aether CSR | `hv.Path` / `hv.VectorField` / Points |
| Display | `plt.show` / `fig.savefig` | `_repr_mimebundle_` / `pn.panel` |

Switch: `backend="mpl"|"hv"` on `plot` / `quick_*` / `batch`.

## Data flow (single map)

1. Optional: `ops.resolve` → paths → `boreal.io.open_fst(...)`.
2. Select var / lead / level (user or batch dim expansion).
3. `meta.resolve(da)` → title, units, `CmcColormap`.
4. `grid.prepare(da, subgrid=...)` → plot-ready lon/lat field.
5. Backend draws fill (+ overlays from aether geometry).
6. `ledger.record(method=..., plot_type=..., backend=...)`.

## Batch flow

`batch(data, spec, dims=["time", "vertical"], workers=N)`:

1. Expand dim coordinates into a job list (m × n …).
2. Each worker: slice → prepare → draw → save path templated from spec.
3. Prefer process pool for matplotlib (GIL / Agg); threads OK for pure I/O prep.
4. Workers must not share a single Figure; one figure per job.

## Success gates (product)

- Notebook: one call `quick_map(da)` shows a correct CMC-looking map.
- Config: YAML alone drives a lead×level PNG tree.
- Metadata: TT without explicit cmap uses GeoMet temperature linear.
- U-grid: `subgrid` is `yin` \| `yang` \| `both` (default `yin`); both panels cover Canada — see [grids-and-yin-yang.md](grids-and-yin-yang.md).
- Compose: four PlotSpecs → 2×2 figure from one call.

See [milestones.md](implementation/milestones.md) for phased delivery.
