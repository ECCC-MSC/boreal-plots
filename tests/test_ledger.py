"""Local usage ledger tests."""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pytest
import xarray as xr

import boreal.plots as cv
from boreal.plots import ledger


def _tt() -> xr.DataArray:
    lat = np.linspace(40.0, 50.0, 6)
    lon = np.linspace(-90.0, -70.0, 8)
    data = np.linspace(-5.0, 10.0, lat.size * lon.size).reshape(lat.size, lon.size)
    return xr.DataArray(
        data,
        dims=("lat", "lon"),
        coords={"lat": lat, "lon": lon},
        name="TT",
        attrs={"fst_nomvar": "TT", "units": "celsius", "grtyp": "L"},
    )


@pytest.fixture(autouse=True)
def _ledger_tmp(tmp_path, monkeypatch: pytest.MonkeyPatch):
    path = tmp_path / "ledger.jsonl"
    monkeypatch.setenv("CMC_VIZ_LEDGER_PATH", str(path))
    # Override session conftest opt-out — exercise default-on path
    monkeypatch.delenv("CMC_VIZ_LEDGER", raising=False)
    ledger.reset_enabled()
    ledger.reset_warn_flag()
    yield path
    ledger.reset_enabled()
    ledger.reset_warn_flag()


def test_quick_map_writes_one_line(_ledger_tmp) -> None:
    path = _ledger_tmp
    fig = cv.quick_map(_tt(), coastlines=False)
    assert fig is not None
    lines = path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    event = json.loads(lines[0])
    assert event["method"] == "quick_map"
    assert event["kind"] == "map"
    assert event["backend"] == "mpl"
    assert event["ok"] is True
    assert event["nomvar"] == "TT"


def test_opt_out_no_write(_ledger_tmp, monkeypatch: pytest.MonkeyPatch) -> None:
    path = _ledger_tmp
    monkeypatch.setenv("CMC_VIZ_LEDGER", "0")
    ledger.reset_enabled()
    cv.quick_map(_tt(), coastlines=False)
    assert not path.exists()


def test_summarize(_ledger_tmp) -> None:
    cv.quick_map(_tt(), coastlines=False)
    cv.plot(_tt(), {"kind": "map", "coastlines": False})
    summary = ledger.summarize()
    assert summary["total"] == 2
    assert summary["method"].get("quick_map") == 1
    assert summary["method"].get("plot") == 1
    assert summary["kind"].get("map") == 2


def test_record_failure_does_not_break_plot(_ledger_tmp, monkeypatch: pytest.MonkeyPatch) -> None:
    from pathlib import Path

    path = _ledger_tmp
    real_open = Path.open

    def flaky(self, *args, **kwargs):
        if Path(self) == path:
            raise OSError("disk full")
        return real_open(self, *args, **kwargs)

    monkeypatch.setattr(Path, "open", flaky)
    ledger.reset_warn_flag()
    with pytest.warns(UserWarning, match="ledger"):
        fig = cv.quick_map(_tt(), coastlines=False)
    assert fig is not None
