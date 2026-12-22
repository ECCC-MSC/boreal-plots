"""Interim power-spectrum plot (numpy FFT; not boreal-stat)."""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import xarray as xr
from matplotlib.figure import Figure

from boreal.plots.backends.mpl import maybe_savefig
from boreal.plots.meta import resolve
from boreal.plots.plots.maps import select_field
from boreal.plots.spec import PlotSpec


def _along_x_psd(field: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Mean 1-D PSD along the last axis (wavenumber index)."""
    data = np.asarray(field, dtype=float)
    if data.ndim == 1:
        rows = data[np.newaxis, :]
    else:
        rows = data.reshape(-1, data.shape[-1])
    n = rows.shape[-1]
    # window + rfft
    win = np.hanning(n)
    specs = []
    for row in rows:
        if not np.any(np.isfinite(row)):
            continue
        r = np.nan_to_num(row, nan=float(np.nanmean(row)))
        r = (r - np.mean(r)) * win
        ft = np.fft.rfft(r)
        specs.append((np.abs(ft) ** 2) / n)
    if not specs:
        raise ValueError("spectrum: no finite data")
    psd = np.mean(np.stack(specs, axis=0), axis=0)
    k = np.arange(psd.size, dtype=float)
    # drop k=0
    return k[1:], psd[1:]


def plot_spectrum(data: xr.Dataset | xr.DataArray, spec: PlotSpec) -> Figure:
    """Log-log PSD of a 2-D field (interim DIY; not boreal-stat)."""
    if spec.backend != "mpl":
        raise ValueError("kind='spectrum' requires backend='mpl'")
    da = select_field(data, spec)
    squeeze = [d for d in da.dims if da.sizes[d] == 1]
    if squeeze:
        da = da.squeeze(squeeze, drop=False)
    if da.ndim != 2:
        raise ValueError(f"spectrum field must be 2-D after selection, got dims={da.dims}")
    k, psd = _along_x_psd(da.values)
    style = resolve(da, spec)
    fig, ax = plt.subplots(figsize=(7, 5), layout="constrained")
    ax.loglog(k, psd, color="C0", lw=1.5, label=style.nomvar or da.name or "field")
    slope = spec.k_ref_slope
    if slope is not None and k.size > 2:
        # guide through mid-band
        mid = k.size // 2
        scale = psd[mid] / (k[mid] ** slope)
        ax.loglog(k, scale * (k**slope), color="0.5", ls="--", lw=1.0, label=f"k^{slope:g}")
    ax.set_xlabel("Wavenumber index (along-x FFT)")
    ax.set_ylabel("PSD (arbitrary)")
    title = spec.title or f"{style.title} — spectrum (interim, not boreal-stat)"
    ax.set_title(title)
    ax.legend(loc="best", fontsize=8)
    ax.grid(True, which="both", alpha=0.3)
    maybe_savefig(fig, spec)
    return fig
