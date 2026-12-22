# M9 — Apps, gallery, particle-stream bonus

**Goal:** Reusable Panel app patterns (tap → series), example gallery, optional
Windy-like particle stream prototype.

**Depends:** M4, M5 (compose/batch nice-to-have)  
**Read:** [backends/holoviz.md](../backends/holoviz.md),
[plot-types/series.md](../plot-types/series.md),
snow-explorer-deploy Viewer pattern; HoloViz panel skills

## In scope

- `boreal.plots.apps` helpers: Filters / DataStore / MapView / SeriesView sketches
- Example Panel script (not a full Snow Explorer clone)
- Gallery of static PNGs + index (aether gallery-inspired)
- Particle stream **bonus** (experimental flag)
- Example notebooks under `examples/`

## Out of scope

- Production deploy of a named CMC web product
- Replacing Snow Explorer

## Agent checklist

- [x] Read panel skills: architecture, material-ui, plotting-in-panel
- [x] Tap → lon/lat → nearest grid point → series update
- [x] Prefer panel-material-ui for new chrome
- [x] `examples/` scripts 01–05 per notebooks.md (`.py` / `.md`; no large `.ipynb`)
- [x] Gallery script + pixi task `gallery`
- [x] Particle stream: mpl streamplot MVP behind `experimental=True`; document limits
- [x] README gallery link
- [x] Playwright smoke **deferred** (needs browser in CI; unit tests cover Viewer/store)

## Acceptance

`panel serve` demo: click map, series updates. Gallery builds at least map /
compose / spectrum images from synthetic or sample FST.

```bash
pixi run -e dev test
pixi run -e dev lint
pixi run -e dev gallery
# manual: panel serve examples/05_tap_series.py --show
```

## Files

`src/boreal/plots/apps/`, `examples/`, `scripts/gallery.py`, docs updates
