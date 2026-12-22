"""Map plot orchestration (select → meta → grid → backend)."""

from __future__ import annotations

from typing import Any

import xarray as xr

from boreal.plots.backends import hv as hv_backend
from boreal.plots.backends import mpl as mpl_backend
from boreal.plots.grid import prepare
from boreal.plots.meta import resolve
from boreal.plots.spec import PlotSpec


def select_field(data: xr.DataArray | xr.Dataset, spec: PlotSpec) -> xr.DataArray:
    """Pick a DataArray and apply sel/isel from PlotSpec."""
    if isinstance(data, xr.Dataset):
        var = spec.var
        if var is None:
            data_vars = list(data.data_vars)
            if len(data_vars) == 1:
                var = data_vars[0]
            else:
                raise KeyError(f"Dataset has multiple variables {data_vars}; set PlotSpec.var")
        if var not in data:
            matches = [
                name for name, da in data.data_vars.items() if str(da.attrs.get("fst_nomvar", "")) == var or name == var
            ]
            if len(matches) == 1:
                var = matches[0]
            else:
                raise KeyError(f"Variable {var!r} not in Dataset; available={list(data.data_vars)}")
        da = data[var]
    elif isinstance(data, xr.DataArray):
        da = data
    else:
        raise TypeError(f"Expected DataArray or Dataset, got {type(data).__name__}")

    if spec.sel:
        sel = {k: v for k, v in spec.sel.items() if k in da.coords or k in da.dims}
        if sel:
            da = da.sel(**sel)
    if spec.isel:
        isel = {k: v for k, v in spec.isel.items() if k in da.dims}
        if isel:
            da = da.isel(**isel)
    return da


def plot_map(data: xr.DataArray | xr.Dataset, spec: PlotSpec) -> Any:
    """Draw a metadata-aware map (mpl Figure or HoloViews element)."""
    da = select_field(data, spec)
    style = resolve(da, spec)
    ready = prepare(da, subgrid=spec.subgrid, projection=spec.projection)
    if spec.backend == "hv":
        obj = hv_backend.draw_map(ready, style, spec, data=data, fill=da)
        hv_backend.maybe_save_hv(obj, spec)
        return obj
    if spec.backend == "mpl":
        fig = mpl_backend.draw_map(ready, style, spec, data=data, fill=da)
        mpl_backend.maybe_savefig(fig, spec)
        return fig
    raise ValueError(f"Unknown backend {spec.backend!r}")
