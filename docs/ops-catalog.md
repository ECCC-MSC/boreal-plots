# Ops catalog

Make operational FST outputs easy to find and open. boreal-plots **vendors** artifacts
from fst-classifier-mojo and regenerates them periodically (user decision).

Upstream:

``classifier_root` in site.local.yaml`

| Artifact | Role |
|----------|------|
| `fst_path_patterns.yaml` | Suite → file_group → absolute path templates + samples |
| `all_unique.parquet` | ~2.76M unique header rows (nomvar, grtyp, ip1, …) |

Vendored location: [`data/ops/`](../data/ops/README.md).

## Resolve flow

```mermaid
flowchart LR
  query["find filters"] --> pq["all_unique.parquet"]
  pq --> keys["suite product_key run_id"]
  keys --> yaml["fst_path_patterns.yaml"]
  yaml --> tmpl["path templates"]
  tmpl --> paths["concrete FST paths"]
  paths --> open["boreal.io.open_fst"]
```

1. **Discover:** filter parquet (`nomvar`, `suite`, `grtyp`, `ip1_kind`, …).
2. **Template:** map `product_key` / file_group → YAML paths.
3. **Instantiate:** fill `{YYYYMMDDZZ}`, `{HHH}`, `{MMM}` / `{MMMM}`, …
4. **Open:** `boreal.io.open_fst(paths, ...)`.

Do **not** shell out to `fst-catalog` Mojo for routine viz; that CLI rebuilds
catalogs. Prefer vendored files (+ optional `PatternsStore` ideas from
`fst_classifier_mojo.browse.patterns`).

## Tokens

| Token | Meaning |
|-------|---------|
| `{YYYYMMDDZZ}` | Run `YYYYMMDDHH` |
| `{HHH}` | Lead / forecast hour |
| `{HHH2}` | Second 3-digit block |
| `{MMM}` / `{MMMM}` | Member-like suffixes |

Literals such as `_wxelements`, `_extra`, `_2D_*` stay in the template.

## Planned API

```python
cv.ops.find(nomvar="TT", suite="gdps", grtyp="Z")
cv.ops.list_suites()
cv.ops.list_products(suite="gdps_20260317")
cv.ops.resolve_paths(suite=..., product=..., run=..., lead=..., member=None)
cv.ops.open(...)  # resolve + open_fst
```

Env overrides (even with vendored defaults):

| Env | Meaning |
|-----|---------|
| `CMC_VIZ_OPS_DIR` | Directory with yaml + parquet |
| `FST_PATH_PATTERNS` | Explicit yaml path (compat with classifier) |

## Vendoring policy

| File | Git |
|------|-----|
| `fst_path_patterns.yaml` | Commit (text, regenerable) |
| `all_unique.parquet` | gitignore; regenerate on HPC or Git LFS if team chooses |
| `all_unique.sample.parquet` | Optional small CI fixture (committed) |

Regenerate procedure: [data/ops/README.md](../data/ops/README.md).

## Live API (M7)

```python
import boreal.plots as cv

cv.ops.list_suites()
cv.ops.list_products("gdps_20260317")
cv.ops.find(nomvar="TT", suite="gdps_20260317", grtyp="Z")
cv.ops.resolve_paths(
    suite="gdps_20260317",
    product="g1_gridpt_usr_prog_pres",
    run="2026080100",
    lead=24,
)
cv.ops.open(suite=..., product=..., run=..., lead=...)  # → boreal.io.open_fst
```

Vendor: `pixi run -e dev vendor-ops` (re-run after suite date bumps).

| Mode | Needs | Notes |
|------|-------|--------|
| CI / laptop | `all_unique.sample.parquet` + yaml | `find` on sample; templates always work |
| HPC | full `all_unique.parquet` (gitignored) | Rich `find`; `exists_only=True` for real files |

Offline: `resolve_paths` / `list_*` are YAML-only; `find` requires parquet/sample.

## Acceptance (M7)

1. `find` returns hits for TT on gdps-like suite from vendored parquet.
2. `resolve_paths` yields existing paths under ``…` (set `ops_suites_root` in site.local.yaml)`
   when run on CMC filesystem (`exists_only=True`, `CMC_VIZ_OPS_LIVE=1` test).
3. Offline mode: yaml-only template expand without parquet.
