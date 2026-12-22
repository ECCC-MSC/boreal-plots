# AGENTS.md

boreal-plots: opinionated plotting for CMC xarray cubes (boreal-io metadata, aether grids,
boreal-colormaps, boreal-stat). Dual backends — **matplotlib** (static/batch) and
**HoloViz** (interactive / Panel). Config-driven (`PlotSpec` dict/YAML) for notebooks
and batch jobs.

**Status:** M9 landed (Panel tap→series, gallery, experimental streamplot). Read
[docs/implementation/milestones.md](docs/implementation/milestones.md) first. Attack one milestone file under
[docs/implementation/milestones/](docs/implementation/milestones/).

Humans: [README.md](README.md). Hub: [docs/README.md](docs/README.md).
Packaging: [PACKAGING.md](PACKAGING.md).

## Read order (agents)

1. This file (hard rules + file map).
2. Assigned milestone under `docs/implementation/milestones/M*.md`.
3. Linked design docs from that milestone (architecture, API, config, …).
4. For HoloViz work: install skills (below), then read panel / hvplot / holoviews / param.

## Commands

```bash
. r.load.dot "${PIXI_SSM:-}"
# glab (GitLab CLI) when needed:
# optional: . r.load.dot "$PIXI_SSM"

pixi install -e dev
pixi run -e dev test
pixi run -e dev lint
```

## HoloViz skills

Clone is gitignored at `holoviz-skills/` (or use
`https://github.com/holoviz-dev/holoviz-skills`). Install into Cursor:

```bash
cd holoviz-skills   # or pip install holoviz-skills
pixi run / pip install -e .
holoviz-skills install --cursor   # → .cursor/skills/
```

Relevant sub-skills: `panel`, `hvplot`, `holoviews`, `param`. GeoViews/datashader/lumen
skill dirs are stubs — follow [docs/backends/holoviz.md](docs/backends/holoviz.md)
and Snow Explorer patterns instead.

No dedicated matplotlib Agent Skill — follow
[docs/backends/matplotlib.md](docs/backends/matplotlib.md).

Modular/Mojo skills under `modular/skills` are **out of scope** for boreal-plots (pure Python).

## File map

| Path | Role |
|------|------|
| `docs/architecture.md` | Layers, backends, data flow |
| `docs/responsibilities.md` | Ownership vs suite siblings |
| `docs/sources.md` | Provenance / inspiration paths |
| `docs/api-sketch.md` | Proposed public API |
| `docs/config-schema.md` | PlotSpec YAML/dict contract |
| `docs/metadata-and-colormaps.md` | fst_* → labels / cmaps |
| `docs/grids-and-yin-yang.md` | Grid prep; yin/yang/both (U-grid) |
| `docs/backends/` | Matplotlib + HoloViz conventions |
| `docs/plot-types/` | Maps, soundings, series, spectra, layouts |
| `docs/ops-catalog.md` | Vendored ops path catalog |
| `docs/ledger.md` | Usage ledger |
| `docs/notebooks.md` | Jupyter + marimo |
| `docs/packaging-future.md` | Pixi / CalVer / CI notes |
| `PACKAGING.md` | Conda publish (internal conda + fortiers) |
| `docs/implementation/milestones.md` | Master attack list |
| `data/ops/README.md` | Vendoring contract (binaries at M7) |
| `src/boreal/plots/` | Installable package |
| `src/boreal/plots/spec.py` | PlotSpec normalize / YAML (M2) |
| `src/boreal/plots/meta.py` | Title / units / cmap resolve (M2) |
| `src/boreal/plots/grid.py` | PlotReady / subgrid prepare (M3) |
| `src/boreal/plots/backends/mpl.py` | Matplotlib map + overlays (M3/M5) |
| `src/boreal/plots/backends/hv.py` | HoloViz maps + isoline Path (M4/M5) |
| `src/boreal/plots/overlays.py` | aether isolines/barbs/extrema → artists (M5) |
| `src/boreal/plots/thermo.py` | DIY skew-T helpers (M5) |
| `src/boreal/plots/plots/sounding.py` | tephigram / hodograph (M5) |
| `src/boreal/plots/compose.py` | Multipanel layout (M6) |
| `src/boreal/plots/batch.py` | Dim fan-out + process pool (M6) |
| `src/boreal/plots/ops/` | Vendored catalog find/resolve/open (M7) |
| `data/ops/` | Vendored yaml + sample parquet (M7) |
| `src/boreal/plots/ledger.py` | Local JSONL usage ledger (M8) |
| `src/boreal/plots/nb.py` | Notebook display helpers (M8) |
| `src/boreal/plots/plots/series.py` | Meteogram MVP (M8) |
| `src/boreal/plots/api.py` | `quick_map` / `plot` / `compose` / `batch` |
| `src/boreal/plots/apps/` | Panel DataStore / MapView / SeriesView (M9) |
| `src/boreal/plots/plots/spectra.py` | Interim DIY spectrum (M9) |
| `scripts/gallery.py` | Static gallery PNGs → `out/gallery/` |
| `pyproject.toml` | Hatch + pixi-in-file |

## Hard rules

- Do not start the next milestone unless the user assigns it.
- Do not reimplement aether `barbs` / `isolines` / `extrema` / `Regridder` — wrap them.
- Do not reimplement boreal-colormaps catalog — call `boreal.colormaps.get(nomvar)`.
- Do not open FST files with fstpy/librmn from boreal-plots — use boreal-io.
- Do not commit the `holoviz-skills/` clone; install skills into `.cursor/skills/`.
- Do not add network telemetry; ledger is local JSONL only ([docs/ledger.md](docs/ledger.md)).
- Colormap defaults: GeoMet-first via `cmc.get(fst_nomvar)`; SPI/origin overrides via PlotSpec.
- Yin-yang U-grid: `subgrid` is `yin` (default) / `yang` / `both` only — not a Canada picker.
- One milestone at a time; check boxes in that milestone file when done.
- Prefer editing design docs over inventing APIs that contradict `api-sketch.md` /
  `config-schema.md` — change the docs first if the contract must move.

## Port / feature checklist

1. Next unchecked item in [docs/implementation/milestones.md](docs/implementation/milestones.md).
2. Open the matching `docs/implementation/milestones/M*.md`.
3. Implement + unit tests; update checklist `[x]`.
4. Lint / test via pixi.
5. Stop; do not start the next milestone unless asked.
