# boreal-plots documentation hub

Three audiences, one fact per place. Agents start at [../AGENTS.md](../AGENTS.md)
and the assigned [milestones/](implementation/milestones) file.

## By audience

| Audience | Read |
|----------|------|
| **User** (notebook / batch) | [api-sketch.md](api-sketch.md), [config-schema.md](config-schema.md), [notebooks.md](notebooks.md), [ops-catalog.md](ops-catalog.md) |
| **Science / product** | [plot-types/](plot-types/), [metadata-and-colormaps.md](metadata-and-colormaps.md), [grids-and-yin-yang.md](grids-and-yin-yang.md), [sources.md](sources.md) |
| **Agent / developer** | [architecture.md](architecture.md), [responsibilities.md](responsibilities.md), [backends/](backends/), [packaging-future.md](packaging-future.md), [milestones.md](implementation/milestones.md) |

## Canonical index

| Doc | Topic |
|-----|--------|
| [architecture.md](architecture.md) | Layers, backends, data flow |
| [responsibilities.md](responsibilities.md) | What boreal-plots owns vs siblings |
| [sources.md](sources.md) | Pointer to inspiration |
| [INSPIRATION.md](INSPIRATION.md) | Suite wraps, ops catalog, HoloViz |
| [api-sketch.md](api-sketch.md) | Public Python surface |
| [config-schema.md](config-schema.md) | PlotSpec dict/YAML |
| [metadata-and-colormaps.md](metadata-and-colormaps.md) | Attrs → labels / cmaps |
| [grids-and-yin-yang.md](grids-and-yin-yang.md) | Grid prep; U-grid policy |
| [backends/matplotlib.md](backends/matplotlib.md) | Static backend |
| [backends/holoviz.md](backends/holoviz.md) | Interactive / Panel |
| [plot-types/maps.md](plot-types/maps.md) | Map fills, overlays, stream |
| [plot-types/sounding.md](plot-types/sounding.md) | Tephigram, hodograph |
| [plot-types/series.md](plot-types/series.md) | Meteograms, tap series |
| [plot-types/spectra.md](plot-types/spectra.md) | Power spectra |
| [plot-types/layouts.md](plot-types/layouts.md) | Compose / multipanel |
| [ops-catalog.md](ops-catalog.md) | Vendored ops paths |
| [ledger.md](ledger.md) | Usage ledger |
| [notebooks.md](notebooks.md) | Jupyter + marimo |
| [packaging-future.md](packaging-future.md) | Pixi / CalVer / CI |
| [milestones.md](implementation/milestones.md) | Attack list |
| [../data/ops/README.md](../data/ops/README.md) | Ops vendoring contract |

## Status

| Milestone | State |
|-----------|--------|
| M0 design docs | done |
| M1 package scaffold | done |
| M2 PlotSpec + meta | done |
| M3 Matplotlib maps | done |
| M4 HoloViz maps | done |
| M5 overlays + soundings | done |
| M6 compose + batch | done |
| M7 ops catalog | done |
| M8 ledger + notebooks | done |
| M9 | done (apps / gallery / stream); Playwright deferred |
