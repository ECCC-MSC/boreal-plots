"""Meteogram / series plots (mpl MVP)."""

from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
import xarray as xr
from matplotlib.figure import Figure

from boreal.plots.backends.mpl import maybe_savefig
from boreal.plots.meta import resolve
from boreal.plots.plots.sounding import sample_profile
from boreal.plots.spec import PlotSpec


def _time_coord(da: xr.DataArray) -> tuple[str, np.ndarray]:
    for name in ("time", "lead", "forecast_period", "forecast_hour"):
        if (
            name in da.coords
            and da.coords[name].size == da.sizes.get(name, da.coords[name].size)
            and (name in da.dims or da.coords[name].ndim == 1)
        ):
            return name, np.asarray(da.coords[name].values)
    # first 1-D dim
    for dim in da.dims:
        return dim, np.asarray(da.coords[dim].values)
    raise ValueError("meteogram needs a time/lead coordinate")


def _var_list(spec: PlotSpec, data: xr.Dataset | xr.DataArray) -> list[str]:
    if spec.vars:
        return list(spec.vars)
    if spec.var:
        return [spec.var]
    if isinstance(data, xr.DataArray):
        return [str(data.name or "field")]
    names = list(data.data_vars)
    if not names:
        raise ValueError("meteogram: no variables to plot")
    return names[:4]  # keep MVP readable


def _lookup(ds: xr.Dataset, name: str) -> xr.DataArray:
    if name in ds:
        return ds[name]
    matches = [n for n, da in ds.data_vars.items() if str(da.attrs.get("fst_nomvar", "")) == name or n == name]
    if len(matches) == 1:
        return ds[matches[0]]
    raise KeyError(f"Variable {name!r} not found; available={list(ds.data_vars)}")


def plot_meteogram(data: xr.Dataset | xr.DataArray, spec: PlotSpec) -> Figure:
    """Stacked time-series at a point (``kind: meteogram``)."""
    if spec.backend != "mpl":
        raise ValueError("kind='meteogram' requires backend='mpl'")

    ds: xr.Dataset | xr.DataArray = data
    if spec.point is not None:
        ds = sample_profile(ds, spec.point)

    names = _var_list(spec, ds)
    series: list[tuple[str, xr.DataArray]] = []
    if isinstance(ds, xr.DataArray):
        series.append((names[0], ds))
    else:
        for name in names:
            series.append((name, _lookup(ds, name)))

    # apply sel/isel lightly
    cleaned: list[tuple[str, xr.DataArray]] = []
    for name, da in series:
        if spec.sel:
            sel = {k: v for k, v in spec.sel.items() if k in da.coords or k in da.dims}
            if sel:
                da = da.sel(**sel)
        if spec.isel:
            isel = {k: v for k, v in spec.isel.items() if k in da.dims}
            if isel:
                da = da.isel(**isel)
        da = da.squeeze(drop=False)
        # drop remaining horizontal size-1 dims
        for d in list(da.dims):
            if da.sizes[d] == 1:
                da = da.squeeze(d, drop=False)
        if da.ndim != 1:
            raise ValueError(f"meteogram var {name!r} must be 1-D after point/sel, got dims={da.dims}")
        cleaned.append((name, da))

    n = len(cleaned)
    fig, axes = plt.subplots(n, 1, figsize=(8, 2.2 * n), sharex=True, layout="constrained")
    if n == 1:
        axes = [axes]
    for ax, (name, da) in zip(axes, cleaned, strict=True):
        tname, tvals = _time_coord(da)
        y = np.asarray(da.values, dtype=float)
        ax.plot(tvals, y, color="C0", lw=1.5)
        style = resolve(da, spec)
        ylabel = style.units or name
        ax.set_ylabel(ylabel)
        ax.set_title(style.title if n == 1 else name)
        ax.grid(True, alpha=0.3)
    axes[-1].set_xlabel(tname)
    if spec.title and n > 1:
        fig.suptitle(spec.title)
    maybe_savefig(fig, spec)
    return fig
