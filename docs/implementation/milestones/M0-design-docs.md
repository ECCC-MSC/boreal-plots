# M0 — Design docs

**Goal:** Multi-file design + milestone documentation only. No package code.

**Depends:** none  
**Blocks:** M1+

## In scope

- AGENTS.md, README.md, .gitignore
- Full `docs/**` tree per plan
- `data/ops/README.md` vendoring contract (no binaries)

## Out of scope

- `pyproject.toml`, `src/`, CI, vendored parquet/yaml bytes
- Installing holoviz-skills into `.cursor/skills/` (documented only)

## Agent checklist

- [x] `.gitignore` (holoviz-skills, pixi, parquet)
- [x] `AGENTS.md` + root `README.md`
- [x] `docs/README.md` hub
- [x] `docs/architecture.md`
- [x] `docs/responsibilities.md`
- [x] `docs/sources.md`
- [x] `docs/api-sketch.md`
- [x] `docs/config-schema.md`
- [x] `docs/metadata-and-colormaps.md`
- [x] `docs/grids-and-yin-yang.md`
- [x] `docs/backends/matplotlib.md` + `holoviz.md`
- [x] `docs/plot-types/{maps,sounding,series,spectra,layouts}.md`
- [x] `docs/ops-catalog.md`, `ledger.md`, `notebooks.md`, `packaging-future.md`
- [x] `data/ops/README.md`
- [x] `docs/implementation/milestones.md` + `M0`–`M9` files
- [ ] User reviews docs; assigns next milestone (usually M1)

## Acceptance

Docs tree exists and matches [milestones.md](../milestones.md). Repo still has
no Python package until M1.

## Files

All under repo root / `docs/` / `data/ops/README.md`.
