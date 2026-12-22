# M6 — Compose and batch

**Goal:** Multipanel compose from PlotSpec lists; parallel batch over lead × level.

**Depends:** M3  
**Read:** [plot-types/layouts.md](../plot-types/layouts.md), [config-schema.md](../config-schema.md),
[api-sketch.md](../api-sketch.md)

## In scope

- `cv.compose(data, panels, layout="2x2", backend="mpl")`
- Compose YAML (`panels:` + `layout:`)
- `cv.batch(data, spec, dims=[...], workers=N, out_dir=template)`
- Process-pool safe mpl Agg workers
- Path templates: `{nomvar}`, `{lead}`, `{level}`, `{time}`

## Out of scope

- Nested compose
- Distributed dask cluster (local workers enough)
- HV compose (deferred; raises clear error)

## Agent checklist

- [x] Layout parser (`2x2`, `[r,c]`, stack)
- [x] Shared colorbar option (same units/cmap)
- [x] Panel labels (a)(b)(c)(d)
- [x] Batch dim cartesian product
- [x] Worker initializer sets Agg
- [x] Failures: collect errors per job; don't silent-skip without log
- [x] Tests: 2×2 synthetic; batch 2×3 → 6 paths
- [x] Example YAML four-panel in docs or examples/

## Acceptance

One call writes a 2×2 PNG from four specs; batch over two dims writes `m*n` files
with only config + dims specified.

## Files

`compose.py`, `batch.py`, tests, `examples/four_panel.yaml`
