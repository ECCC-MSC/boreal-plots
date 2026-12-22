# YAML + batch over lead × level

Single-panel PlotSpec stays one map; fan-out is the `batch` API.

```python
import boreal.plots as cv

# tt_map.yaml:
#   kind: map
#   var: TT
#   coastlines: true

paths = cv.batch(
    ds,                         # Dataset with dims time × level × y × x
    "tt_map.yaml",
    dims=["time", "level"],
    workers=4,
    out_dir="out/batch/TT_{lead:03d}_{level}.png",
)
```

Path template keys: `{nomvar}`, `{lead}`, `{level}`, `{time}` (and raw dim names).

See [docs/ops-catalog.md](../docs/ops-catalog.md) to resolve real FST paths, then
`boreal.io.open_fst` into `ds`.
