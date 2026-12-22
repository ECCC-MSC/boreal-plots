# Plot types: tephigram and hodograph

## Inputs

Vertical profile at a point (or column):

- Temperature (`TT` / `fst_nomvar`)
- Dewpoint or humidity (`TD` / `HU` / `HR`) as available
- Wind `UU`/`VV` for hodograph
- Vertical coord: pressure preferred (`to_pressure` via aether if hybrid)

Selection: PlotSpec `point: {lon, lat}` or `isel` on x/y; `sample_profile`
picks the **nearest horizontal index** by squared lat/lon distance (not
geodesic).

## Tephigram (`kind: tephigram`)

| Key | Meaning |
|-----|---------|
| `p_top` / `p_bottom` | Pressure limits (hPa) |
| `show_parcel` | Stub in M5 (warns; no CAPE productization) |
| `backend` | `mpl` only |

**M5 implementation:** DIY **skew-T–log-p** stand-in (`x = T + skew·log(p0/p)`,
`y = -log(p)`), pure numpy/matplotlib — **no MetPy**. Background: isotherms,
dry adiabats, mixing-ratio lines, approximate moist adiabats. Classic UK/CMC
tephigram coordinates are deferred; the API kind name stays `tephigram`.

## Hodograph (`kind: hodograph`)

| Key | Meaning |
|-----|---------|
| `rings` | Speed ring list (default `[10,20,30,40]`) |
| `colors_by_height` | Colormap along wind curve by pressure |
| `unit` | `knots` \| `m_s` |

Pure matplotlib UV plane. Wind components should carry units attrs when coming
from FST (m/s → knots conversion for display when `unit=knots`).

## Acceptance

1. Synthetic TT/TD/UU/VV profile → tephi + hodo side by side (`plot_sounding_pair`).
2. Real FST column via boreal-io + nearest point (later ops path).
3. Titles/units from metadata.
