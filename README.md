# boreal.plots

![boreal.plots](boreal-plots-logo.png)

Opinionated helpers to plot CMC model fields with less boilerplate — maps, graphs,
and batch products — on top of the CMC Python suite.

```text
FST / BURP ──► boreal-io (xarray + rich metadata)
                  │
                  ├─► aether          (grids, regrid, barbs, isolines)
                  ├─► boreal-colormaps   (GeoMet / SPI / WMS fills)
                  ├─► boreal-stat        (spectra, reductions)
                  └─► boreal-plots         (this project: PlotSpec → mpl | HoloViz)
```

**Status:** Through **M9** (Panel tap→series, gallery, experimental stream). See
[docs/implementation/milestones.md](docs/implementation/milestones.md).

Import name: **`boreal.plots`**. Distro: **boreal-plots**. `import cmcviz` warns and still works.

Privacy: a local usage ledger (JSONL under XDG state) records which APIs/kinds run;
no network. Opt out with `CMC_VIZ_LEDGER=0`.

## What you will get

- Quick plots in Jupyter / marimo (`quick_map`, `cv.nb.show`)
- Full control via dict / YAML `PlotSpec` (batchable over lead × level)
- Matplotlib (static) and HoloViz (interactive / Panel) backends
- Metadata-aware titles, units, and colormaps from boreal-io attrs
- Tephigrams, hodographs, wind barbs, isolines, meteograms, multipanel compose
- Ops path helpers from a vendored FST path catalog (M7)
- Local usage ledger (what APIs get used most; opt-out via env)
- Panel tap→series demo (`cv.apps.map_with_series`) and static gallery PNGs

## Install / develop

```bash
# Optional: . scripts/site_env.sh && . r.load.dot "$PIXI_SSM"
pixi install -e dev
pixi run -e dev test
pixi run -e dev lint
pixi run -e dev gallery   # → out/gallery/
pixi run -e dev -- python -c "import boreal.plots; print(boreal.plots.__version__)"
```

Consumer install, once published: `pixi add -c conda-forge boreal-plots`. Operational suite roots go in `site.local.yaml` (`ops_suites_root`); catalog patterns are relative to that root. See [PACKAGING.md](PACKAGING.md).

## Docs

| Audience | Start here |
|----------|------------|
| Humans | [docs/README.md](docs/README.md) |
| Agents | [AGENTS.md](AGENTS.md) |
| Architecture | [docs/architecture.md](docs/architecture.md) |
| Milestones | [docs/implementation/milestones.md](docs/implementation/milestones.md) |
| Packaging | [PACKAGING.md](PACKAGING.md) |

## Suite siblings (workspace)

| Project | Role |
|---------|------|
| [boreal-io](the project repository | FST/BURP → xarray |
| [aether](the project repository | Grids / interpolation |
| [boreal-colormaps](the project repository | CMC fill colormaps |
| [boreal-stat](the project repository | Stats / spectra |
| [boreal-postproc](the project repository | Field post-processing |

## License

LGPL-3.0-or-later — see [LICENSE](LICENSE).

Mojo and MAX (Modular) are proprietary runtimes; their terms are separate from
this package license. Suite deps that use Mojo (for example aether) need a
Modular-compatible install (for example the max-nightly conda channel).

