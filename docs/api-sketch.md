# Public API sketch

Proposed surface for `import boreal.plots` (package name TBD at M1: prefer `boreal.plots`).
This is the contract milestones implement against. Change this doc before code if needed.

## Quick path (notebooks)

```python
import boreal.plots as cv

cv.quick_map(da)                          # metadata + default cmap; U → subgrid=yin
cv.quick_map(ds, var="TT", level=500)
cv.quick_plot(da, kind="meteogram")       # non-map kinds
cv.quick_map(da, backend="hv")            # interactive
```

Rules:

- Accept `xr.DataArray` or `xr.Dataset` (+ optional `var=` / nomvar).
- Defaults from [metadata-and-colormaps.md](metadata-and-colormaps.md) and
  [grids-and-yin-yang.md](grids-and-yin-yang.md).
- Return backend handle (Figure or HoloViews/Panel object); never require a save path.

## Full PlotSpec path

```python
fig = cv.plot(data, spec)                 # spec: dict | Path | PlotSpec
fig = cv.plot(data, "configs/tt_500.yaml")
view = cv.plot(data, spec, backend="hv")
```

`plot` normalizes spec → prepares data → draws once (no dim fan-out).

## Compose (M6)

```python
fig = cv.compose(
    data,
    [spec_tt, spec_uu, spec_vv, spec_pn],
    layout="2x2",
    backend="mpl",
    panel_labels=True,
    share_colorbar=False,
    suptitle="Surface package",
)
fig = cv.compose(data, "examples/four_panel.yaml")
```

- Each child spec may select different vars/overlays.
- Shared Dataset (or dict of Datasets keyed by panel index/var).
- mpl only in M6; see [plot-types/layouts.md](plot-types/layouts.md).

## Batch (M6)

```python
paths = cv.batch(
    data,
    spec,
    dims=["time", "level"],
    backend="mpl",
    workers=8,
    out_dir="products/{nomvar}/{lead:03d}_{level}.png",
)
```

- Cartesian product over listed dims present on the cube.
- Each job is an independent map plot + save (Agg process pool when `workers>1`).
- Failures collected into `BatchError` after all jobs finish (successes kept).
- Path keys: `{nomvar}`, `{lead}`, `{level}`, `{time}` (+ raw dim names).

## Ops discovery (M7)

```python
hits = cv.ops.find(nomvar="TT", suite="gdps_20260317", grtyp="Z")
paths = cv.ops.resolve_paths(
    suite="gdps_20260317",
    product="g1_gridpt_usr_prog_pres",
    run="2026080100",
    lead=24,
)
ds_list = cv.ops.open(
    suite="gdps_20260317",
    product="g1_gridpt_usr_prog_pres",
    run="2026080100",
    lead=24,
)
# or cv.ops.open(paths=paths, ...)
```

Vendored yaml + parquet under `data/ops/` (`pixi run -e dev vendor-ops`).
Details: [ops-catalog.md](ops-catalog.md).

## Kind-specific helpers (thin)

```python
cv.map.fill(da, **opts)
cv.map.barbs(uu, vv, **opts)
cv.map.isolines(da, levels=...)
cv.sounding.tephigram(profile_ds, **opts)
cv.sounding.hodograph(uu, vv, **opts)
cv.series.meteogram(ds, point=..., **opts)
cv.spectra.power(da, **opts)
```

These build a PlotSpec and call `plot`. Prefer them for discoverability; `plot` remains canonical.

## Spec + metadata (M2)

```python
from boreal.plots.spec import normalize, load_yaml, load_compose
from boreal.plots.meta import resolve, MetaStyle

spec = normalize({"kind": "map", "var": "TT", "level": 850})
spec = load_yaml("tt_850.yaml")          # single-panel only
doc = load_compose("panels.yaml")        # ComposeDocument stub (layout in M6)

style: MetaStyle = resolve(da)           # GeoMet-first via boreal.colormaps.get
style = resolve(da, spec)                # honors title, cmap, cmap_origin, vmin/vmax
```

`MetaStyle` fields: `title`, `units`, `nomvar`, `cmap` (`CmcColormap` or `None`),
`norm`, `mpl_name`, `cmap_name`, `warning` (set on viridis fallback).

## Maps (M3 mpl / M4 hv)

```python
import boreal.plots as cv

fig = cv.quick_map(da)                          # matplotlib Figure; subgrid=yin
fig = cv.quick_map(ds, var="TT", level=850)
fig = cv.plot(da, {"kind": "map", "savefig": {"path": "out.png"}})
obj = cv.quick_map(da, backend="hv")            # GeoViews/HoloViews element
obj = cv.plot(da, {"kind": "map", "backend": "hv"})
```

Live path: `select` → `meta.resolve` → `grid.prepare` → `backends.mpl|hv.draw_map`.
U-grid: `subgrid` ∈ `{yin, yang, both}` (`both` → dual-panel).
Geographic zoom: `extent` is a named preset (`Canada`, `quebec`, `bc`, …) or
`[lon0, lon1, lat0, lat1]`; applied via aether.viz PlateCarree convention
(`cv.apply_extent` / `cv.list_extents`).

### Overlays + soundings (M5)

```python
fig = cv.plot(ds, {
    "kind": "map", "var": "TT",
    "overlays": [
        {"type": "isolines", "var": "GZ", "levels": 12},
        {"type": "barbs", "u": "UU", "v": "VV", "stride": 8},
        {"type": "extrema", "var": "PN", "min_prominence": 4},
    ],
})
# HV: isolines → hv.Path; barbs/extrema warn and skip

fig = cv.plot(profile, {"kind": "tephigram", "p_top": 100})   # DIY skew-T–log-p
fig = cv.plot(profile, {"kind": "hodograph", "rings": [10, 20, 30]})
from boreal.plots.plots.sounding import sample_profile, plot_sounding_pair
col = sample_profile(ds, {"lon": -80.0, "lat": 50.0})  # nearest index
```

Geometry always via aether (`isolines` / `barbs` / `extrema`); never raw grid UV
on geo axes. Tephigram kind is a skew-T stand-in (no MetPy).

## Module layout (planned)

```text
boreal.plots/
  __init__.py          # quick_map, plot, normalize, load_yaml
  api.py               # public plot entry points
  spec.py              # PlotSpec, normalize, load_yaml, load_compose
  meta.py              # MetaStyle, resolve
  grid.py              # PlotReady, prepare (M3)
  overlays.py          # aether → artists (M5)
  thermo.py            # DIY skew-T helpers (M5)
  compose.py
  batch.py
  ledger.py
  ops/
  backends/mpl.py      # map fill + overlays (M3/M5)
  backends/hv.py       # QuadMesh + isoline Path (M4/M5)
  plots/maps.py        # map orchestration (M3)
  plots/sounding.py    # tephigram / hodograph (M5)
  plots/series.py
  plots/spectra.py
```

## Return types

| API | `backend="mpl"` | `backend="hv"` |
|-----|-----------------|----------------|
| `quick_map` / `plot` | `Figure` | HoloViews `Element` or `Overlay` |
| `compose` | `Figure` | `Layout` / Panel |
| `batch` | `list[pathlib.Path]` | same (saved artifacts) |
| Panel app helpers (M9) | — | `pn.viewable.Viewer` |

## Errors

- Unknown backend → `ValueError`
- Missing nomvar / var → `KeyError` with available names
- Unsupported grtyp without grid prep → clear `GridError` suggesting aether regrid
- Ledger failures never fail the plot (warn once)

## Logging / ledger (M8)

Every public entry point (`quick_map`, `plot`, `compose`, `batch`) records one
JSONL event when enabled ([ledger.md](ledger.md)). Default on; `CMC_VIZ_LEDGER=0`
opts out. Notebook helpers: `cv.nb.show`, `cv.nb.mpl_inline`, `cv.load_spec`.
Meteogram: `cv.plot(ds, {"kind": "meteogram", "vars": ["TT", "HU"], "point": {...}})`.
