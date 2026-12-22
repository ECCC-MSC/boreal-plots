# M5 — Overlays and soundings

**Goal:** Isolines + wind barbs on maps; tephigram + hodograph kinds.

**Depends:** M3  
**Read:** [plot-types/maps.md](../plot-types/maps.md), [plot-types/sounding.md](../plot-types/sounding.md);
aether `barbs` / `isolines` / `extrema` APIs

## In scope

- PlotSpec `overlays[]` for isolines, barbs, extrema (mpl first; HV best-effort)
- Wrap aether geometry — do not reimplement marching squares / barb staffs
- `kind: tephigram` and `kind: hodograph` (mpl)
- Point sampling helper for profiles

## Out of scope

- Particle stream (M9)
- Full thermo parcel diagnostics productization
- Classic UK/CMC tephigram coordinates (M5 uses skew-T–log-p stand-in)
- MetPy dependency

## Agent checklist

- [x] Overlay schema validation in spec.normalize
- [x] `aether.isolines` → mpl LineCollection
- [x] `aether.barbs` → mpl draw (respect stride, EN knots)
- [x] `aether.extrema` → H/L markers
- [x] Refuse raw UV on geo axes without aether path
- [x] Tephigram kind → DIY skew-T–log-p (no MetPy; classic tephi deferred)
- [x] Hodograph rings + height coloring
- [x] Tests with synthetic 2D + synthetic profile
- [x] HV overlays: isolines Path live; barbs/extrema deferred with warning

## Acceptance

YAML with TT fill + GZ isolines + UV barbs produces one PNG; tephi+hodo from
synthetic profile.

## Files

`overlays.py`, `backends/mpl.py`, `backends/hv.py`, `plots/sounding.py`,
`thermo.py`, tests, artifacts
