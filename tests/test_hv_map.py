"""HoloViz map element tests (headless, no browser)."""

from __future__ import annotations

import numpy as np
import pytest
import xarray as xr
from holoviews.core import Element, Layout, Overlay
from holoviews.core.options import Store

import boreal.plots as cv


def _latlon_tt() -> xr.DataArray:
    lat = np.linspace(40.0, 60.0, 8)
    lon = np.linspace(-100.0, -60.0, 10)
    data = np.linspace(-10.0, 20.0, lat.size * lon.size).reshape(lat.size, lon.size)
    return xr.DataArray(
        data,
        dims=("lat", "lon"),
        coords={"lat": lat, "lon": lon},
        name="TT",
        attrs={
            "fst_nomvar": "TT",
            "long_name": "Air temperature",
            "units": "celsius",
            "grtyp": "L",
        },
    )


def _u_stack() -> xr.DataArray:
    yin_ny = 6
    ny, nx = 12, 8
    lat = np.linspace(-40.0, 40.0, ny)
    lon = np.linspace(0.0, 90.0, nx)
    lon2, lat2 = np.meshgrid(lon, lat)
    data = np.arange(ny * nx, dtype=float).reshape(ny, nx)
    return xr.DataArray(
        data,
        dims=("y", "x"),
        coords={"lat": (("y", "x"), lat2), "lon": (("y", "x"), lon2)},
        name="TT",
        attrs={"fst_nomvar": "TT", "units": "celsius", "grtyp": "U", "yin_ny": yin_ny},
    )


def _find_quadmesh(obj: object) -> Element:
    if isinstance(obj, Overlay):
        for child in obj:
            try:
                return _find_quadmesh(child)
            except TypeError:
                continue
        raise TypeError("no QuadMesh in Overlay")
    if isinstance(obj, Layout):
        return _find_quadmesh(obj[0])
    if isinstance(obj, Element) and "lon" in [d.name for d in obj.kdims]:
        return obj
    raise TypeError(f"unexpected type {type(obj)}")


def test_quick_map_hv_element() -> None:
    obj = cv.quick_map(_latlon_tt(), backend="hv", coastlines=False)
    assert isinstance(obj, (Element, Overlay, Layout))
    qm = _find_quadmesh(obj)
    assert [d.name for d in qm.kdims] == ["lon", "lat"]
    style = Store.lookup_options("bokeh", qm, "style")
    assert style.kwargs.get("cmap") == "cmc.TEMPERATURE_LINEAR"


def test_hv_with_coastlines_overlay() -> None:
    obj = cv.quick_map(_latlon_tt(), backend="hv", coastlines=True)
    assert isinstance(obj, Overlay)


def test_hv_u_both_layout() -> None:
    obj = cv.plot(_u_stack(), {"kind": "map", "backend": "hv", "subgrid": "both", "coastlines": False})
    assert isinstance(obj, Layout)
    assert len(obj) == 2


def test_hv_savefig_best_effort(tmp_path) -> None:
    path = tmp_path / "tt_hv.png"
    obj = cv.plot(
        _latlon_tt(),
        {
            "kind": "map",
            "backend": "hv",
            "coastlines": False,
            "savefig": {"path": str(path)},
        },
    )
    assert obj is not None
    # export may or may not create file depending on selenium/chrome; no hard fail


def test_reject_unknown_backend() -> None:
    with pytest.raises(ValueError, match="backend"):
        cv.plot(_latlon_tt(), {"kind": "map", "backend": "plotly"})
