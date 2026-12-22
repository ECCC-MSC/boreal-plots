#!/usr/bin/env python3
"""Panel tap → series demo.

Serve::

    panel serve examples/05_tap_series.py --show
"""

from __future__ import annotations

import numpy as np
import panel as pn
import xarray as xr

import boreal.plots as cv

pn.extension("bokeh")


def _cube() -> xr.Dataset:
    time = np.arange(0, 24, 3)
    lat = np.linspace(45.0, 55.0, 16)
    lon = np.linspace(-90.0, -70.0, 20)
    lon2, lat2 = np.meshgrid(lon, lat)
    data = np.zeros((time.size, lat.size, lon.size))
    for i, t in enumerate(time):
        data[i] = 10.0 + 0.2 * t + 0.1 * (lat2 - 50.0) + 2.0 * np.sin(np.deg2rad(lon2))
    return xr.Dataset(
        {"TT": (["time", "lat", "lon"], data, {"fst_nomvar": "TT", "units": "celsius"})},
        coords={"time": time, "lat": lat, "lon": lon},
    )


app = cv.apps.map_with_series(_cube(), var="TT", time_dim="time")

if __name__ == "__main__":
    # Local debug without panel serve CLI
    pn.serve(app, port=0, show=False, threaded=False)
