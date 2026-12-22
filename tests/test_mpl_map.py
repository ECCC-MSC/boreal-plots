"""Matplotlib map smoke tests (Agg)."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pytest
import xarray as xr
from matplotlib.figure import Figure

import boreal.plots as cv
from boreal.plots.grid import prepare
from boreal.plots.meta import resolve
from boreal.plots.spec import normalize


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
    """Synthetic U stack: yin 6 rows + yang 6 rows."""
    yin_ny = 6
    ny, nx = 12, 8
    lat = np.linspace(-40.0, 40.0, ny)
    lon = np.linspace(0.0, 90.0, nx)
    lon2, lat2 = np.meshgrid(lon, lat)
    data = np.arange(ny * nx, dtype=float).reshape(ny, nx)
    return xr.DataArray(
        data,
        dims=("y", "x"),
        coords={
            "lat": (("y", "x"), lat2),
            "lon": (("y", "x"), lon2),
        },
        name="TT",
        attrs={"fst_nomvar": "TT", "units": "celsius", "grtyp": "U", "yin_ny": yin_ny},
    )


def test_quick_map_returns_figure() -> None:
    da = _latlon_tt()
    fig = cv.quick_map(da)
    assert isinstance(fig, Figure)
    style = resolve(da)
    assert style.cmap_name == "TEMPERATURE-LINEAR"
    assert style.subtitle is not None and "celsius" in style.subtitle
    # left title + subtitle are axes text artists (stacked above the map)
    geo = [ax for ax in fig.axes if hasattr(ax, "projection")]
    assert geo
    texts = [t.get_text() or "" for t in geo[0].texts]
    assert any("Air temperature" in t for t in texts)
    assert any("celsius" in t for t in texts)


def test_savefig_writes_png(tmp_path) -> None:
    path = tmp_path / "tt.png"
    fig = cv.plot(
        _latlon_tt(),
        {"kind": "map", "savefig": {"path": str(path), "dpi": 80}},
    )
    assert isinstance(fig, Figure)
    assert path.is_file()
    assert path.stat().st_size > 0


def test_prepare_u_yin_yang_both() -> None:
    da = _u_stack()
    yin = prepare(da, subgrid="yin")
    yang = prepare(da, subgrid="yang")
    both = prepare(da, subgrid="both")
    assert yin.mode == "geo"
    assert yin.field.shape[0] == 6
    assert yang.field.shape[0] == 6
    assert both.mode == "u_dual"
    assert both.field.shape[0] == 12
    assert both.yin_ny == 6


def test_plot_u_subgrids() -> None:
    da = _u_stack()
    for sub in ("yin", "yang"):
        fig = cv.plot(da, {"kind": "map", "subgrid": sub, "coastlines": False})
        assert isinstance(fig, Figure)
        assert len(fig.axes) >= 1
    fig_both = cv.plot(da, {"kind": "map", "subgrid": "both", "coastlines": False})
    assert isinstance(fig_both, Figure)
    # two geo axes + colorbar axes possible
    assert len([ax for ax in fig_both.axes if hasattr(ax, "projection")]) == 2


def test_hv_backend_accepted() -> None:
    obj = cv.plot(_latlon_tt(), {"kind": "map", "backend": "hv", "coastlines": False})
    assert obj is not None


def test_reject_unimplemented_kind() -> None:
    with pytest.raises(ValueError, match="kind"):
        cv.plot(_latlon_tt(), {"kind": "series", "backend": "mpl"})


def test_normalize_default_subgrid_yin() -> None:
    spec = normalize({"kind": "map"})
    assert spec.subgrid == "yin"
