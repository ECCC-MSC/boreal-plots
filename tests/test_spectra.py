"""Interim DIY spectrum plots."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import numpy as np
import xarray as xr
from matplotlib.figure import Figure

import boreal.plots as cv


def test_spectrum_2d_figure() -> None:
    lat = np.linspace(40, 60, 24)
    lon = np.linspace(-100, -60, 48)
    lon2, lat2 = np.meshgrid(lon, lat)
    da = xr.DataArray(
        np.sin(3 * np.deg2rad(lon2)) + 0.1 * lat2,
        dims=("lat", "lon"),
        coords={"lat": lat, "lon": lon},
        name="TT",
        attrs={"fst_nomvar": "TT", "units": "celsius"},
    )
    fig = cv.plot(da, {"kind": "spectrum", "k_ref_slope": -3.0})
    assert isinstance(fig, Figure)
    assert fig.axes
    title = fig.axes[0].get_title()
    assert "interim" in title.lower() or "spectrum" in title.lower()
