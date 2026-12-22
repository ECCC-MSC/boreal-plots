"""Compose / layout tests (mpl)."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pytest
import xarray as xr
import yaml
from matplotlib.figure import Figure

import boreal.plots as cv
from boreal.plots.compose import parse_layout


def _surface_ds(*, nlat: int = 12, nlon: int = 16) -> xr.Dataset:
    lat = np.linspace(40.0, 60.0, nlat)
    lon = np.linspace(-100.0, -60.0, nlon)
    lon2, lat2 = np.meshgrid(lon, lat)
    tt = 0.3 * (lat2 - 50.0) + 5.0 * np.sin(np.deg2rad(lon2))
    uu = np.full_like(tt, 6.0)
    vv = np.full_like(tt, 2.0)
    wspeed = np.hypot(uu, vv)
    pn = 1010.0 + 5.0 * np.cos(np.deg2rad(lon2))
    gz = 5600.0 + 20.0 * (lat2 - 50.0)
    return xr.Dataset(
        {
            "TT": (["y", "x"], tt, {"fst_nomvar": "TT", "units": "celsius", "grtyp": "L"}),
            "WSPEED": (["y", "x"], wspeed, {"fst_nomvar": "UV", "units": "m/s", "grtyp": "L"}),
            "UU": (["y", "x"], uu, {"fst_nomvar": "UU", "units": "m/s", "grtyp": "L"}),
            "VV": (["y", "x"], vv, {"fst_nomvar": "VV", "units": "m/s", "grtyp": "L"}),
            "PN": (["y", "x"], pn, {"fst_nomvar": "PN", "units": "hPa", "grtyp": "L"}),
            "GZ": (["y", "x"], gz, {"fst_nomvar": "GZ", "units": "dam", "grtyp": "L"}),
        },
        coords={"lat": (("y", "x"), lat2), "lon": (("y", "x"), lon2)},
    )


def test_parse_layout() -> None:
    assert parse_layout("2x2") == (2, 2)
    assert parse_layout("1x4") == (1, 4)
    assert parse_layout([3, 2]) == (3, 2)
    assert parse_layout("stack", n_panels=4) == (4, 1)
    with pytest.raises(ValueError):
        parse_layout("nope")


def test_compose_2x2() -> None:
    ds = _surface_ds()
    panels = [
        {"kind": "map", "var": "TT", "coastlines": False},
        {"kind": "map", "var": "WSPEED", "coastlines": False},
        {"kind": "map", "var": "PN", "coastlines": False},
        {"kind": "map", "var": "GZ", "coastlines": False},
    ]
    fig = cv.compose(ds, panels, layout="2x2", panel_labels=True, suptitle="pkg")
    assert isinstance(fig, Figure)
    geo = [ax for ax in fig.axes if hasattr(ax, "projection")]
    assert len(geo) == 4
    labels = {t.get_text() for ax in geo for t in ax.texts}
    assert "(a)" in labels and "(d)" in labels


def test_compose_yaml_png(tmp_path) -> None:
    ds = _surface_ds()
    path = tmp_path / "four.yaml"
    out = tmp_path / "four.png"
    path.write_text(
        yaml.dump(
            {
                "layout": "2x2",
                "backend": "mpl",
                "suptitle": "YAML compose",
                "panel_labels": True,
                "savefig": {"path": str(out), "dpi": 80},
                "panels": [
                    {"kind": "map", "var": "TT", "coastlines": False},
                    {"kind": "map", "var": "WSPEED", "coastlines": False},
                    {"kind": "map", "var": "PN", "coastlines": False},
                    {"kind": "map", "var": "GZ", "coastlines": False},
                ],
            }
        ),
        encoding="utf-8",
    )
    fig = cv.compose(ds, path)
    assert out.is_file()
    assert out.stat().st_size > 0
    import matplotlib.pyplot as plt

    plt.close(fig)


def test_share_colorbar_same_units() -> None:
    lat = np.linspace(40, 50, 8)
    lon = np.linspace(-90, -70, 10)
    lon2, lat2 = np.meshgrid(lon, lat)
    a = xr.DataArray(
        lat2,
        dims=("y", "x"),
        coords={"lat": (("y", "x"), lat2), "lon": (("y", "x"), lon2)},
        name="A",
        attrs={"fst_nomvar": "TT", "units": "celsius"},
    )
    b = a.copy()
    b.name = "B"
    ds = xr.Dataset({"A": a, "B": b})
    fig = cv.compose(
        ds,
        [
            {"kind": "map", "var": "A", "coastlines": False, "colorbar": False},
            {"kind": "map", "var": "B", "coastlines": False, "colorbar": False},
        ],
        layout="1x2",
        share_colorbar=True,
        panel_labels=False,
    )
    assert isinstance(fig, Figure)


def test_compose_rejects_hv() -> None:
    ds = _surface_ds()
    with pytest.raises(ValueError, match="mpl"):
        cv.compose(ds, [{"kind": "map", "var": "TT", "coastlines": False}], layout="1x1", backend="hv")
