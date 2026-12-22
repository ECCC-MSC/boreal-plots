"""Named geographic extents + projection-safe apply."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import cartopy.crs as ccrs
import matplotlib.pyplot as plt
import numpy as np
import pytest
import xarray as xr

import boreal.plots as cv
from boreal.plots.extents import (
    EXTENTS,
    apply_extent,
    list_extents,
    lonlat_bbox_sample,
    projected_limits,
    resolve_extent,
)
from boreal.plots.spec import normalize


def test_list_extents_covers_requested_regions() -> None:
    names = set(list_extents())
    for key in (
        "global",
        "north_america",
        "canada",
        "quebec",
        "east",
        "west",
        "british_columbia",
    ):
        assert key in names
    assert names == set(EXTENTS)


@pytest.mark.parametrize(
    ("raw", "canonical"),
    [
        ("Canada", "canada"),
        ("NA", "north_america"),
        ("north america", "north_america"),
        ("bc", "british_columbia"),
        ("British Columbia", "british_columbia"),
        ("QC", "quebec"),
        ("Québec", "quebec"),
        ("east", "east"),
        ("West", "west"),
        ("global", "global"),
        ("globe", "global"),
    ],
)
def test_resolve_named_aliases(raw: str, canonical: str) -> None:
    assert resolve_extent(raw) == EXTENTS[canonical]


def test_resolve_explicit_list() -> None:
    assert resolve_extent([-80.0, -57.0, 44.5, 63.0]) == [-80.0, -57.0, 44.5, 63.0]


def test_resolve_none() -> None:
    assert resolve_extent(None) is None


def test_resolve_unknown_raises() -> None:
    with pytest.raises(ValueError, match="Unknown extent"):
        resolve_extent("Atlantis")


def test_normalize_resolves_extent_name() -> None:
    spec = normalize({"kind": "map", "extent": "Quebec"})
    assert spec.extent == EXTENTS["quebec"]


def test_normalize_keeps_explicit_extent() -> None:
    box = [-100.0, -60.0, 40.0, 60.0]
    spec = normalize({"kind": "map", "extent": box})
    assert spec.extent == box


def test_apply_extent_platecarree() -> None:
    box = EXTENTS["canada"]
    lon0, lon1, lat0, lat1 = box
    fig = plt.figure()
    ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
    assert apply_extent(ax, "Canada") == box
    x0, x1, y0, y1 = ax.get_extent(ccrs.PlateCarree())
    assert x0 == pytest.approx(lon0)
    assert x1 == pytest.approx(lon1)
    assert y0 == pytest.approx(lat0)
    assert y1 == pytest.approx(lat1)
    plt.close(fig)


def test_apply_extent_lambert_frames_canada() -> None:
    """Same lon/lat box works under Lambert (aether PlateCarree→projection pattern)."""
    box = EXTENTS["canada"]
    fig = plt.figure()
    ax = fig.add_subplot(1, 1, 1, projection=ccrs.LambertConformal(central_longitude=-95.0))
    assert apply_extent(ax, box) == box
    x0, x1, y0, y1 = ax.get_extent()
    assert np.isfinite([x0, x1, y0, y1]).all()
    assert x1 > x0 and y1 > y0
    plate = ccrs.PlateCarree()
    # Winnipeg-ish inside Canada → inside axes; equatorial Atlantic outside.
    inside = ax.projection.transform_point(-97.0, 50.0, plate)
    outside = ax.projection.transform_point(0.0, 0.0, plate)
    assert x0 <= inside[0] <= x1 and y0 <= inside[1] <= y1
    assert not (x0 <= outside[0] <= x1 and y0 <= outside[1] <= y1)
    plt.close(fig)


def test_projected_limits_finite_for_lambert() -> None:
    fig = plt.figure()
    ax = fig.add_subplot(1, 1, 1, projection=ccrs.LambertConformal(central_longitude=-95.0))
    x0, x1, y0, y1 = projected_limits(ax, -141.0, -52.0, 41.0, 84.0)
    assert np.isfinite([x0, x1, y0, y1]).all()
    assert x1 > x0 and y1 > y0
    lon, lat = lonlat_bbox_sample(-141.0, -52.0, 41.0, 84.0, n_edge=5)
    assert lon.size == lat.size >= 16
    plt.close(fig)


def test_plot_with_named_extent() -> None:
    lat = np.linspace(40.0, 70.0, 12)
    lon = np.linspace(-140.0, -50.0, 16)
    data = np.linspace(-10.0, 20.0, lat.size * lon.size).reshape(lat.size, lon.size)
    da = xr.DataArray(
        data,
        dims=("lat", "lon"),
        coords={"lat": lat, "lon": lon},
        name="TT",
        attrs={"fst_nomvar": "TT", "units": "celsius", "grtyp": "L"},
    )
    fig = cv.plot(da, {"kind": "map", "extent": "quebec", "brand": False})
    geo = [ax for ax in fig.axes if hasattr(ax, "projection")]
    assert geo
    x0, x1, y0, y1 = geo[0].get_extent(ccrs.PlateCarree())
    q = EXTENTS["quebec"]
    assert x0 == pytest.approx(q[0], abs=1.0)
    assert x1 == pytest.approx(q[1], abs=1.0)
    assert y0 == pytest.approx(q[2], abs=1.0)
    assert y1 == pytest.approx(q[3], abs=1.0)
