# M2 — Core PlotSpec + metadata / colormap resolve

**Goal:** Normalize dict/YAML → `PlotSpec`; resolve titles/units/cmaps from boreal-io attrs.

**Depends:** M1  
**Read:** [api-sketch.md](../api-sketch.md), [config-schema.md](../config-schema.md),
[metadata-and-colormaps.md](../metadata-and-colormaps.md)

## In scope

- `boreal.plots.spec` — dataclass, `normalize`, `load_yaml`
- `boreal.plots.meta` — title/units/cmap resolution via `boreal.colormaps`
- Validation errors for unknown keys (strict)
- Unit tests with synthetic attrs (no FST required)

## Out of scope

- Drawing (M3/M4)
- Ops resolve (M7)

## Agent checklist

- [x] `PlotSpec` fields match config-schema v1
- [x] `normalize(dict) -> PlotSpec`
- [x] `load_yaml(path) -> PlotSpec` (+ compose document parser stub OK)
- [x] `meta.resolve(da) -> MetaStyle` (title, units, cmap, norm)
- [x] GeoMet-first: mock/real `cmc.get("TT")` path
- [x] `cmap_origin` filter honored when set
- [x] Missing `fst_nomvar` fallback documented + tested
- [x] Pixi dev dep on `boreal-colormaps` / `boreal.colormaps`
- [x] Tests for strict unknown key rejection
- [x] Update api-sketch if field names change

## Acceptance

```python
from boreal.plots.spec import load_yaml, normalize
from boreal.plots.meta import resolve
spec = normalize({"kind": "map", "var": "TT", "level": 850})
style = resolve(da)  # synthetic DataArray with fst_nomvar=TT
assert style.cmap is not None
```

## Files

`src/boreal/plots/spec.py`, `meta.py`, `tests/test_spec.py`, `tests/test_meta.py`
