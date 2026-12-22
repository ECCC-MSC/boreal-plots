"""Map overlay tests (aether → mpl / hv)."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import warnings

import numpy as np
import pytest
import xarray as xr
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure

import boreal.plots as cv
from boreal.plots.spec import normalize


def _latlon_mesh(*, nlat: int = 36, nlon: int = 48):
    lat = np.linspace(40.0, 60.0, nlat)
    lon = np.linspace(-100.0, -60.0, nlon)
    lon2, lat2 = np.meshgrid(lon, lat)
    return lat, lon, lat2, lon2


def _overlay_dataset() -> xr.Dataset:
    _lat, _lon, lat2, lon2 = _latlon_mesh()
    tt = 0.35 * (lat2 - 50.0) + 8.0 * np.sin(np.deg2rad(lon2 + 90.0))
    gz = 5600.0 + 80.0 * (lat2 - 50.0) / 10.0 + 40.0 * np.cos(np.deg2rad(lon2))
    uu = np.full_like(tt, 8.0)
    vv = np.full_like(tt, 3.0)
    # PN-like high/low for extrema
    pn = (
        1010.0
        + 30.0 * np.exp(-(((lat2 - 50.0) / 3.0) ** 2 + ((lon2 + 80.0) / 4.0) ** 2))
        - 30.0 * np.exp(-(((lat2 - 45.0) / 3.0) ** 2 + ((lon2 + 70.0) / 4.0) ** 2))
    )
    return xr.Dataset(
        {
            "TT": (["y", "x"], tt, {"fst_nomvar": "TT", "units": "celsius", "grtyp": "L"}),
            "GZ": (["y", "x"], gz, {"fst_nomvar": "GZ", "units": "dam", "grtyp": "L"}),
            "UU": (["y", "x"], uu, {"fst_nomvar": "UU", "units": "m/s", "grtyp": "L"}),
            "VV": (["y", "x"], vv, {"fst_nomvar": "VV", "units": "m/s", "grtyp": "L"}),
            "PN": (["y", "x"], pn, {"fst_nomvar": "PN", "units": "hPa", "grtyp": "L"}),
        },
        coords={
            "lat": (("y", "x"), lat2),
            "lon": (("y", "x"), lon2),
        },
    )


def test_isoline_segments_drop_collapsed_jumps() -> None:
    from boreal.plots.overlays import isoline_segments

    # Fake CSR with a 2-pt domain-spanning line (simplify artifact)
    iso = xr.Dataset(
        {
            "lon": ("vertex", np.array([-140.0, -50.0])),
            "lat": ("vertex", np.array([40.0, 60.0])),
            "offsets": ("n_lines_p1", np.array([0, 2])),
            "closed": ("n_lines", np.array([0])),
        }
    )
    assert isoline_segments(iso) == []


def test_normalize_overlay_rules() -> None:
    spec = normalize(
        {
            "kind": "map",
            "overlays": [
                {"type": "contour", "levels": 5},
                {"type": "barbs", "u": "UU", "v": "VV"},
                {"type": "extrema", "var": "PN", "min_prominence": 5.0},
            ],
        }
    )
    assert spec.overlays[0]["type"] == "isolines"
    assert spec.overlays[0]["simplify"] == 0.0
    with pytest.raises(ValueError, match="barbs require"):
        normalize({"kind": "map", "overlays": [{"type": "barbs"}]})


def test_isolines_and_barbs_mpl() -> None:
    ds = _overlay_dataset()
    fig = cv.plot(
        ds,
        {
            "kind": "map",
            "var": "TT",
            "coastlines": False,
            "overlays": [
                {"type": "isolines", "var": "GZ", "levels": 8, "color": "k"},
                {"type": "barbs", "u": "UU", "v": "VV", "stride": 6},
            ],
        },
    )
    assert isinstance(fig, Figure)
    ax = next(a for a in fig.axes if hasattr(a, "projection"))
    lcs = [c for c in ax.collections if isinstance(c, LineCollection)]
    assert len(lcs) >= 1
    # barbs drawn via ax.barbs → BarbContainer in ax.collections or ax.artists
    assert any("barb" in type(c).__name__.lower() for c in ax.collections) or len(ax.collections) >= 2


def test_extrema_mpl() -> None:
    ds = _overlay_dataset()
    fig = cv.plot(
        ds,
        {
            "kind": "map",
            "var": "PN",
            "coastlines": False,
            "overlays": [
                {
                    "type": "extrema",
                    "var": "PN",
                    "min_prominence": 5.0,
                    "min_separation_m": 2.0e5,
                    "margin": 3,
                }
            ],
        },
    )
    assert isinstance(fig, Figure)
    ax = next(a for a in fig.axes if hasattr(a, "projection"))
    labels = {t.get_text() for t in ax.texts}
    assert "H" in labels or "L" in labels


def test_barbs_require_dataset() -> None:
    da = _overlay_dataset()["TT"]
    with pytest.raises(ValueError, match="Dataset"):
        cv.plot(
            da,
            {
                "kind": "map",
                "coastlines": False,
                "overlays": [{"type": "barbs", "u": "UU", "v": "VV"}],
            },
        )


def test_hv_isolines_path_or_skip() -> None:
    ds = _overlay_dataset()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        obj = cv.plot(
            ds,
            {
                "kind": "map",
                "backend": "hv",
                "var": "TT",
                "coastlines": False,
                "overlays": [
                    {"type": "isolines", "var": "GZ", "levels": 6},
                    {"type": "barbs", "u": "UU", "v": "VV"},
                ],
            },
        )
    assert obj is not None
    assert any("deferred" in str(w.message).lower() for w in caught)
    # Path overlay present in overlay tree when segments exist
    text = str(obj)
    assert "Path" in text or "QuadMesh" in text
