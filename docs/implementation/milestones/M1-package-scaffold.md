# M1 — Package scaffold

**Goal:** Empty but installable `boreal.plots` package with pixi, CalVer, lint/test stubs, CI skeleton.

**Depends:** M0  
**Read first:** [packaging-future.md](../packaging-future.md), [PACKAGING.md](../../PACKAGING.md), boreal-colormaps + boreal-stat `pyproject.toml`

## In scope

- `pyproject.toml` (pixi-in-file, hatchling, hatch-vcs CalVer)
- `src/boreal/plots/` with `__init__.py` exporting placeholder version
- `tests/` smoke import test
- `Makefile`, `PACKAGING.md` or conda-recipe stubs
- `.gitlab-ci.yml` lint + test (+ conda stubs OK)
- LICENSE chosen and recorded
- `pixi.lock` after `pixi install`

## Out of scope

- Real plotting code (M2+)
- Vendoring ops binaries (M7)

## Agent checklist

- [x] Load pixi: `. r.load.dot `pixi_ssm` in site.local.yaml`
- [x] Add `pyproject.toml` mimicking suite (channels: internal conda, fortiers, conda-forge)
- [x] Features: `local`, `dev`, `packaging`
- [x] Editable `boreal.plots` via `feature.local.pypi-dependencies`
- [x] Dev deps: pytest, ruff, pyyaml; soft pins for matplotlib (not required to import yet)
- [x] `src/boreal/plots/__init__.py` with `__version__`
- [x] `pixi run -e dev test` passes (import smoke)
- [x] `pixi run -e dev lint` passes
- [x] CI YAML with pixi SSM path
- [x] README install section updated for real commands
- [x] First commit / tag strategy documented (do not tag unless user asks)

## Acceptance

```bash
pixi install -e dev
pixi run -e dev test
pixi run -e dev lint
python -c "import boreal.plots; print(boreal.plots.__version__)"
```

## Files to touch

`pyproject.toml`, `pixi.lock`, `src/boreal/plots/`, `tests/`, `Makefile`,
`.gitlab-ci.yml`, `LICENSE`, `README.md`, optional `conda-recipe/`, `PACKAGING.md`
