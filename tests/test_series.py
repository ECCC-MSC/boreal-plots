"""Meteogram / series tests."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pytest
import xarray as xr
from matplotlib.figure import Figure

import boreal.plots as cv


def _time_tt() -> xr.Dataset:
    time = np.arange(0, 24, 3)
    lat = np.array([45.0, 50.0, 55.0])
    lon = np.array([-90.0, -80.0, -70.0])
    tt = np.zeros((time.size, lat.size, lon.size))
    for i, t in enumerate(time):
        tt[i] = 10.0 + 0.1 * t + np.linspace(0, 2, lat.size)[:, None]
    hu = tt * 0.5
    return xr.Dataset(
        {
            "TT": (["time", "lat", "lon"], tt, {"fst_nomvar": "TT", "units": "celsius"}),
            "HU": (["time", "lat", "lon"], hu, {"fst_nomvar": "HU", "units": "kg/kg"}),
        },
        coords={"time": time, "lat": lat, "lon": lon},
    )


def test_meteogram_figure() -> None:
    ds = _time_tt()
    fig = cv.plot(
        ds,
        {
            "kind": "meteogram",
            "vars": ["TT", "HU"],
            "point": {"lon": -80.0, "lat": 50.0},
        },
    )
    assert isinstance(fig, Figure)
    assert len(fig.axes) == 2


def test_meteogram_rejects_hv() -> None:
    with pytest.raises(ValueError, match="mpl"):
        cv.plot(_time_tt(), {"kind": "meteogram", "var": "TT", "backend": "hv", "point": {"lon": -80, "lat": 50}})
