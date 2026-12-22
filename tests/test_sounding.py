"""Sounding / sample_profile tests (DIY skew-T + hodograph)."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pytest
import xarray as xr
from matplotlib.figure import Figure

import boreal.plots as cv
from boreal.plots.plots.sounding import plot_sounding_pair, sample_profile


def _profile_column() -> xr.Dataset:
    p = np.array([1000.0, 850.0, 700.0, 500.0, 300.0, 200.0])
    tt = np.array([20.0, 10.0, 0.0, -15.0, -40.0, -55.0])
    td = tt - np.array([5.0, 8.0, 10.0, 12.0, 15.0, 18.0])
    uu = np.linspace(2.0, 25.0, p.size)
    vv = np.linspace(-1.0, 10.0, p.size)
    return xr.Dataset(
        {
            "TT": ("pressure", tt, {"fst_nomvar": "TT", "units": "celsius"}),
            "TD": ("pressure", td, {"fst_nomvar": "TD", "units": "celsius"}),
            "UU": ("pressure", uu, {"fst_nomvar": "UU", "units": "m/s"}),
            "VV": ("pressure", vv, {"fst_nomvar": "VV", "units": "m/s"}),
        },
        coords={"pressure": ("pressure", p, {"units": "hPa"})},
    )


def _grid_with_point() -> xr.Dataset:
    lat = np.array([45.0, 50.0, 55.0])
    lon = np.array([-90.0, -80.0, -70.0])
    p = np.array([1000.0, 700.0, 500.0])
    # mark cell (1,1) uniquely via TT offset
    tt = np.zeros((p.size, lat.size, lon.size))
    for j in range(lat.size):
        for i in range(lon.size):
            tt[:, j, i] = 10.0 + j + 0.1 * i
    tt[:, 1, 1] = 99.0  # target nearest to (50, -80)
    return xr.Dataset(
        {
            "TT": (
                ["pressure", "lat", "lon"],
                tt,
                {"fst_nomvar": "TT", "units": "celsius"},
            ),
            "UU": (
                ["pressure", "lat", "lon"],
                np.ones_like(tt) * 5.0,
                {"fst_nomvar": "UU", "units": "m/s"},
            ),
            "VV": (
                ["pressure", "lat", "lon"],
                np.ones_like(tt) * 2.0,
                {"fst_nomvar": "VV", "units": "m/s"},
            ),
        },
        coords={"pressure": p, "lat": lat, "lon": lon},
    )


def test_sample_profile_nearest_index() -> None:
    ds = _grid_with_point()
    col = sample_profile(ds, {"lon": -79.5, "lat": 50.2})
    assert float(col["TT"].isel(pressure=0)) == 99.0


def test_plot_tephigram() -> None:
    fig = cv.plot(
        _profile_column(),
        {"kind": "tephigram", "p_top": 150.0, "p_bottom": 1000.0},
    )
    assert isinstance(fig, Figure)


def test_plot_hodograph() -> None:
    fig = cv.plot(
        _profile_column(),
        {
            "kind": "hodograph",
            "rings": [10, 20, 30],
            "colors_by_height": True,
            "unit": "knots",
        },
    )
    assert isinstance(fig, Figure)


def test_sounding_pair() -> None:
    fig = plot_sounding_pair(
        _profile_column(),
        cv.normalize({"kind": "tephigram", "colors_by_height": True}),
    )
    assert isinstance(fig, Figure)
    assert len(fig.axes) >= 2


def test_tephigram_rejects_hv() -> None:
    with pytest.raises(ValueError, match="mpl"):
        cv.plot(_profile_column(), {"kind": "tephigram", "backend": "hv"})
