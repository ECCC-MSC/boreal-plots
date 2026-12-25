# Packaging

Implemented at **M1**. Live entry points: root [`pyproject.toml`](../pyproject.toml),
[`PACKAGING.md`](../PACKAGING.md), [`Makefile`](../Makefile),
[`.gitlab-ci.yml`](../.gitlab-ci.yml).

Mimics the CMC suite: **pixi embedded in `pyproject.toml`**, hatchling + hatch-vcs
CalVer, conda publish to internal conda + fortiers. Pure Python **noarch** — **no Mojo**.

## Templates used

| Aspect | Copied from |
|--------|-------------|
| No-Mojo pixi / optional mpl+hv / noarch | [boreal-colormaps](the project repository |
| CalVer + hatch-vcs + CI lint/test | [boreal-stat](the project repository |
| Channels | internal conda conda-cmc prod, fortiers, conda-forge |

## Project metadata

- Distro: `boreal-plots`; import: `boreal.plots`
- CalVer tags: `v20YY.M.N` (do not tag until ready to publish)
- License: **LGPL-3.0-or-later**
- Optional extras: `mpl`, `hv`, `spectra`, `ops`

## Pixi

```bash
. r.load.dot "${PIXI_SSM:-}"
pixi install -e dev
pixi run -e dev test
pixi run -e dev lint
```

Features: `local` (editable), `dev` (pytest, ruff, pyyaml, soft matplotlib),
`packaging` (hatch, rattler-build, jinja).

Suite runtime deps (`boreal-io`, `aether`, `boreal-colormaps`, …) land with later
milestones as needed. Avoid declaring PyPI `aether` if name collision risk —
conda/pixi only.

## CI

Stages: `lint` → `test` → `conda_build` → `conda_test` → `conda_publish`.

Jobs: ruff, pytest smoke (no ops filesystem), noarch recipe via jinja generator.

## Out of scope (still)

- Full gallery publishing
- Vendoring full parquet (M7)
- Panel production deploy
