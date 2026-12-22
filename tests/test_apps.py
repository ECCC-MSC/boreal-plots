"""Panel apps: map_with_series (no browser)."""

from __future__ import annotations

import numpy as np
import panel as pn
import xarray as xr

import boreal.plots as cv


def _time_cube() -> xr.Dataset:
    time = np.arange(0, 12, 3)
    lat = np.linspace(45.0, 55.0, 12)
    lon = np.linspace(-90.0, -70.0, 16)
    _lon2, lat2 = np.meshgrid(lon, lat)
    data = np.zeros((time.size, lat.size, lon.size))
    for i, t in enumerate(time):
        data[i] = 10.0 + 0.2 * t + 0.1 * (lat2 - 50.0)
    return xr.Dataset(
        {"TT": (["time", "lat", "lon"], data, {"fst_nomvar": "TT", "units": "celsius"})},
        coords={"time": time, "lat": lat, "lon": lon},
    )


def test_map_with_series_viewer_and_point_update() -> None:
    pn.extension("bokeh")
    ds = _time_cube()
    app = cv.apps.map_with_series(ds, var="TT", time_dim="time")
    assert isinstance(app, pn.viewable.Viewer)
    store = app._map.store
    store.set_point(-80.0, 50.0)
    series = store.series_1d()
    assert series is not None
    assert "time" in series.dims
    assert series.size == ds.sizes["time"]
    # SeriesView pane should hold a Curve after update
    app._series._update()
    obj = app._series._pane.object
    assert obj is not None
    assert len(obj) > 0 or hasattr(obj, "data")
