"""Metadata / colormap resolve tests (synthetic attrs, no FST)."""

from __future__ import annotations

import numpy as np
import pytest
import xarray as xr

from boreal.plots.meta import resolve
from boreal.plots.spec import normalize


def _tt_da() -> xr.DataArray:
    return xr.DataArray(
        np.zeros((2, 2)),
        dims=("y", "x"),
        name="TT",
        attrs={
            "fst_nomvar": "TT",
            "long_name": "Air temperature",
            "units": "celsius",
        },
        coords={"level": 850},
    )


def test_resolve_tt_geomet_default() -> None:
    style = resolve(_tt_da())
    assert style.nomvar == "TT"
    assert style.units == "celsius"
    assert style.cmap is not None
    assert style.cmap_name == "TEMPERATURE-LINEAR"
    assert style.mpl_name == "cmc.TEMPERATURE_LINEAR"
    assert "Air temperature" in style.title
    assert style.subtitle is not None
    assert "850" in style.subtitle
    assert "celsius" in style.subtitle
    assert style.warning is None


def test_resolve_title_override() -> None:
    spec = normalize({"title": "Custom title"})
    style = resolve(_tt_da(), spec)
    assert style.title == "Custom title"


def test_resolve_cmap_origin_geomet() -> None:
    spec = normalize({"cmap_origin": "geomet"})
    style = resolve(_tt_da(), spec)
    assert style.cmap is not None
    assert style.cmap.origin == "geomet"
    assert style.cmap_name == "TEMPERATURE-LINEAR"


def test_resolve_cmap_origin_spi_no_nomvar_match() -> None:
    """SPI catalog has no TT nomvar links → fallback, origin filter still applied."""
    spec = normalize({"cmap_origin": "spi"})
    with pytest.warns(UserWarning, match="cmap_origin"):
        style = resolve(_tt_da(), spec)
    assert style.cmap is None
    assert style.mpl_name == "viridis"
    assert style.warning is not None


def test_resolve_explicit_cmap_in_origin() -> None:
    spec = normalize({"cmap": "COB_Seq_MHue_BuGn", "cmap_origin": "spi"})
    style = resolve(_tt_da(), spec)
    assert style.cmap is not None
    assert style.cmap_name == "COB_Seq_MHue_BuGn"
    assert style.cmap.origin == "spi"


def test_resolve_missing_nomvar_fallback() -> None:
    da = xr.DataArray(np.zeros((2, 2)), dims=("y", "x"), name=None)
    with pytest.warns(UserWarning, match="viridis"):
        style = resolve(da)
    assert style.nomvar is None
    assert style.cmap is None
    assert style.mpl_name == "viridis"
    assert style.warning is not None


def test_resolve_bad_cmap_raises() -> None:
    spec = normalize({"cmap": "NOT_A_REAL_CMAP_XYZ"})
    with pytest.raises(ValueError, match="Unknown colormap"):
        resolve(_tt_da(), spec)


def test_resolve_vmin_vmax() -> None:
    spec = normalize({"vmin": -10.0, "vmax": 30.0})
    style = resolve(_tt_da(), spec)
    assert style.norm is not None
    assert style.norm.vmin == -10.0
    assert style.norm.vmax == 30.0


def test_acceptance_normalize_and_resolve() -> None:
    spec = normalize({"kind": "map", "var": "TT", "level": 850})
    assert spec.var == "TT"
    style = resolve(_tt_da())
    assert style.cmap is not None
