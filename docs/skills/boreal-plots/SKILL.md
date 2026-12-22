---
name: boreal-plots
description: Plot CMC xarray cubes with boreal-plots (quick_map, PlotSpec, matplotlib or HoloViz). Wraps aether isolines and boreal-colormaps; does not read FST itself.
---

# boreal-plots

Opinionated plots for CMC model fields. Import `boreal.plots`.

Open files with boreal-io. Colormaps come from boreal-colormaps. Isolines, barbs, and regrids come from aether. This package turns a `PlotSpec` into a matplotlib or HoloViz figure.

## Install

```bash
pixi install -e dev
pixi run -e dev test
```

## Common jobs

```python
import boreal.plots as cv

cv.quick_map(ds["TT"])
```

```python
spec = {
    "kind": "map",
    "field": "TT",
    "backend": "mpl",
}
cv.plot(ds, spec)
```

Operational paths: patterns in the vendored catalog are relative to `ops_suites_root` in `site.local.yaml`.

```python
from boreal.plots.ops import resolve_paths

paths = resolve_paths("gdps", "pres", run="2026080100", lead=0)
```

## Non-goals

No FST decode (boreal-io). No new colormap definitions (boreal-colormaps). No regrid math (aether).
