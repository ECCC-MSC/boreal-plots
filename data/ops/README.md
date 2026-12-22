# Vendored ops catalog

This directory holds **vendored** copies of fst-classifier-mojo outputs so
boreal-plots can resolve operational FST paths without a live dependency on that repo.

Design: [docs/ops-catalog.md](../../docs/ops-catalog.md).

## Files

| File | Tracked in git? | Source |
|------|-----------------|--------|
| `fst_path_patterns.yaml` | Yes | Copy from classifier root |
| `all_unique.parquet` | No (gitignore) | Classifier `all_unique.parquet` |
| `all_unique.sample.parquet` | Yes (CI fixture) | Filtered TT + `gdps_20260317` ≤500 rows |
| `SOURCE.txt` | Yes | Upstream path + UTC time + commit |

## Upstream

```text
"${CMC_CLASSIFIER_ROOT:-}"
```

Regenerate upstream when suites change:

```bash
. r.load.dot "${PIXI_SSM:-}"
cd /path/to/fst-classifier-mojo
pixi run merge-unique          # refreshes all_unique.parquet
pixi run gen-patterns          # refreshes fst_path_patterns.yaml
```

## Vendor into boreal-plots (periodic)

Re-run after **suite date bumps** or when path patterns drift:

```bash
pixi run -e dev vendor-ops
# optional: UPSTREAM=/other/path pixi run -e dev vendor-ops
```

Commit yaml + sample + `SOURCE.txt`. Do not commit the full parquet unless the
team adopts Git LFS.

## Runtime lookup order

1. `CMC_VIZ_OPS_DIR` if set
2. Parent of `FST_PATH_PATTERNS` (file or dir)
3. Package data `boreal.plots/data/ops` (installed wheel)
4. Repo `data/ops/` (editable checkout)

## Usage

```python
import boreal.plots as cv

hits = cv.ops.find(nomvar="TT", suite="gdps_20260317", grtyp="Z")
paths = cv.ops.resolve_paths(
    suite="gdps_20260317",
    product="g1_gridpt_usr_prog_pres",
    run="2026080100",
    lead=24,
)
# On HPC with real files:
paths = cv.ops.resolve_paths(..., exists_only=True)
ds_list = cv.ops.open(suite="gdps_20260317", product="g1_gridpt_usr_prog_pres",
                      run="2026080100", lead=24)
```

**CI / offline:** sample parquet is enough for `find`. YAML alone drives
`resolve_paths` / `list_suites` / `list_products`. Full parquet on HPC unlocks
richer discovery across all suites.

## Status

M7: vendored + `boreal.plots.ops` API live.
