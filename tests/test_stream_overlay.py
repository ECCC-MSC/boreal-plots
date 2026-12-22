"""Experimental mpl streamplot overlay."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pytest
import xarray as xr
from matplotlib.figure import Figure

import boreal.plots as cv


def _regular_uv_ds() -> xr.Dataset:
    lat = np.linspace(40.0, 60.0, 24)
    lon = np.linspace(-100.0, -60.0, 36)
    _lon2, lat2 = np.meshgrid(lon, lat)
    tt = 0.3 * (lat2 - 50.0)
    return xr.Dataset(
        {
            "TT": (["lat", "lon"], tt, {"fst_nomvar": "TT", "units": "celsius", "grtyp": "L"}),
            "UU": (["lat", "lon"], np.full_like(tt, 5.0), {"fst_nomvar": "UU", "units": "m/s"}),
            "VV": (["lat", "lon"], np.full_like(tt, 2.0), {"fst_nomvar": "VV", "units": "m/s"}),
        },
        coords={"lat": lat, "lon": lon},
    )


def test_stream_requires_experimental() -> None:
    ds = _regular_uv_ds()
    with pytest.raises(ValueError, match="experimental"):
        cv.plot(
            ds,
            {
                "kind": "map",
                "var": "TT",
                "coastlines": False,
                "overlays": [{"type": "stream", "u": "UU", "v": "VV"}],
            },
        )
    plt.close("all")


def test_stream_draws_with_experimental() -> None:
    ds = _regular_uv_ds()
    fig = cv.plot(
        ds,
        {
            "kind": "map",
            "var": "TT",
            "coastlines": False,
            "experimental": True,
            "overlays": [{"type": "stream", "u": "UU", "v": "VV", "density": 0.8}],
        },
    )
    assert isinstance(fig, Figure)
    assert fig.axes
    plt.close(fig)
