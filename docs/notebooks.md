# Jupyter and marimo

boreal-plots must be trivial in notebooks: few imports, sensible defaults, both backends.

## Jupyter

```python
import boreal.plots as cv
# da from boreal.io.open_fst(...)  — or any DataArray with lon/lat + fst_nomvar

cv.quick_map(da)                 # matplotlib Figure (default)
obj = cv.quick_map(da, backend="hv")  # GeoViews QuadMesh (+ coasts); notebook displays it

# Same PlotSpec path:
cv.plot(da, {"kind": "map", "backend": "hv", "subgrid": "yin"})
```

HoloViz maps share `grid.prepare` / `meta.resolve` with mpl (GeoMet `cmc.*` cmaps via
`boreal.colormaps` Bokeh registration). No tiles by default; coasts when `coastlines=True`.

Helpers (M8 — live):

| Helper | Role |
|--------|------|
| `cv.nb.mpl_inline()` | Best-effort `%matplotlib inline`; no-op outside IPython |
| `cv.nb.show(obj)` | `IPython.display.display` when available; else returns `obj` |
| `cv.load_spec(path)` | Alias of `load_yaml` → PlotSpec |

IPyWidgets / Panel in Jupyter: follow HoloViz panel skill (`pn.extension` once).

## marimo

- Return HoloViews / matplotlib objects from cells; marimo displays them.
- Prefer pure functions: `def plot(da): return cv.quick_map(da)`.
- Avoid global pyplot state; use explicit Figure returns (`cv.nb.show` is a no-op
  without IPython and still returns the object for the cell value).
- For reactive UIs, Panel Viewer or marimo UI elements calling `cv.plot`.

## Recommended notebook flow

1. Resolve ops paths or local FST.
2. `open_fst` → Dataset.
3. `quick_map` / PlotSpec YAML next to the notebook.
4. Escalate to `compose` / `batch` without rewriting style logic.

## Examples (M9)

Runnable scripts (no Jupyter kernel required):

```bash
pixi run -e dev python examples/01_quick_map.py
pixi run -e dev python examples/03_compose_2x2.py
pixi run -e dev python examples/04_spectrum.py
panel serve examples/05_tap_series.py --show
```

| File | Content |
|------|---------|
| `examples/01_quick_map.py` | Synthetic TT + `quick_map` |
| `examples/02_yaml_batch.md` | How-to for `cv.batch` + path template |
| `examples/03_compose_2x2.py` | Four-panel compose |
| `examples/04_spectrum.py` | Interim DIY spectrum |
| `examples/05_tap_series.py` | Panel `map_with_series` |

Static PNG gallery: `pixi run -e dev gallery` → `out/gallery/`.
