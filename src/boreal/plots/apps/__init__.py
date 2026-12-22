"""Panel app helpers (tap → series)."""

from __future__ import annotations

from typing import Any

import panel as pn
import xarray as xr

from boreal.plots.apps.store import DataStore
from boreal.plots.apps.views import TapSeriesApp

__all__ = ["DataStore", "TapSeriesApp", "map_with_series"]


def map_with_series(
    ds: xr.Dataset,
    *,
    var: str = "TT",
    time_dim: str = "time",
    point: dict[str, float] | None = None,
) -> pn.viewable.Viewer:
    """Build a Panel Viewer: HV map tap updates a point series.

    Serve with::

        panel serve examples/05_tap_series.py --show
    """
    pn.extension("bokeh")
    store = DataStore(ds=ds, var=var, time_dim=time_dim)
    if point is not None:
        store.set_point(float(point["lon"]), float(point["lat"]))
    elif "lon" in ds.coords and "lat" in ds.coords:
        lon = ds.coords["lon"]
        lat = ds.coords["lat"]
        store.set_point(float(lon.values.ravel()[lon.size // 2]), float(lat.values.ravel()[lat.size // 2]))
    return TapSeriesApp(store)
