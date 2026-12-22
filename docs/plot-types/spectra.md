# Plot type: power spectrum

**Interim (M9):** `kind: spectrum` uses a numpy along-x FFT PSD on a 2-D field
(log-log mpl axes, optional `k_ref_slope`). Title notes “interim (not boreal-stat)”.
Full spherical-harmonic / SPEC bridge waits on a boreal-stat dependency.

Bridge **boreal-stat** spectral outputs (and/or pyshtools patterns from
`power_spectrum_prototype`) to opinionated log-log plots when that API lands.

## Computation ownership

| Step | Owner |
|------|--------|
| Spherical harmonic / packed SPEC ops | **boreal-stat** (`ggacof`, `amplitude`, …) — deferred |
| Interim 2-D FFT PSD | **boreal-plots** (`plots/spectra.py`) |
| Legacy notebook pyshtools path | Migrate callers to boreal-stat when parity exists |
| Plotting | **boreal-plots** |

## UX (`kind: spectrum`)

```python
# Interim DIY (gallery / examples/04_spectrum.py)
cv.plot(da, {"kind": "spectrum", "k_ref_slope": -3.0})

# Future boreal-stat path (not wired yet)
# cv.spectra.power(da, levels=[850, 500, 250], backend="mpl")
cv.plot(ds, {"kind": "spectrum", "var": "TT", "sel": {"pres": 500}})
```

### Visual conventions (from prototype)

- Log-log: total wavenumber vs PSD
- Optional top axis: wavelength
- Reference slope (e.g. k⁻³) as guide line
- Multi-level overlays with distinct colors / marker sizes
- UV: spectrum of wind modulus when UU/VV provided
- Compare mode: two spectra + correlation annotation (optional)

## Config keys

| Key | Meaning |
|-----|---------|
| `levels` | Vertical levels to overlay |
| `k_ref_slope` | float or null |
| `compare` | second dataset / da |
| `x_top_wavelength` | bool |

## Acceptance

1. Reproduce prototype-style figure from a boreal-io opened global field + boreal-stat.
2. Batch over levels via `cv.batch(..., dims=["vertical"])`.
3. HV variant optional (mpl is enough for M5–M6).
