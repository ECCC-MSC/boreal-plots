# M7 — Vendored ops catalog

**Goal:** Vendor classifier artifacts; `boreal.plots.ops` find/resolve/open helpers.

**Depends:** M1 (parallel with M2–M4 OK)  
**Read:** [ops-catalog.md](../ops-catalog.md), [data/ops/README.md](../README.md)

## In scope

- Copy/regenerate `fst_path_patterns.yaml` into `data/ops/` (commit)
- Local `all_unique.parquet` (gitignore) + committed `all_unique.sample.parquet`
- `SOURCE.txt` with upstream stamp
- `scripts/vendor_ops.py` (or pixi task `vendor-ops`)
- `boreal.plots.ops.find` / `resolve_paths` / `open`
- Env `CMC_VIZ_OPS_DIR`

## Out of scope

- Re-running Mojo cataloger inside boreal-plots CI
- Depending on fst-classifier-mojo as a pip package (optional soft import of
  PatternsStore ideas only)

## Agent checklist

- [x] Implement vendor script from upstream paths in data/ops/README
- [x] Commit yaml + sample parquet + SOURCE.txt
- [x] Loader prefers CMC_VIZ_OPS_DIR then package data
- [x] Token fill for run/lead/member
- [x] `find` filters on sample parquet in CI
- [x] Integration note: full parquet on HPC for real resolve
- [x] Pixi task `vendor-ops`
- [x] Docs: how often to regenerate (e.g. after suite date bump)

## Acceptance

On CMC filesystem with full parquet present: resolve a gdps TT pres path that
exists. In CI: tests pass against sample only.

## Files

`data/ops/*`, `scripts/vendor_ops.py`, `src/boreal/plots/ops/`, tests
