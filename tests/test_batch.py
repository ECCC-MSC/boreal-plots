"""Batch fan-out tests (mpl Agg)."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import importlib
from pathlib import Path

import numpy as np
import pytest
import xarray as xr

import boreal.plots as cv
from boreal.plots.batch import BatchError

batch_mod = importlib.import_module("boreal.plots.batch")


def _cube() -> xr.Dataset:
    time = np.array([0, 6])
    level = np.array([850, 700, 500])
    lat = np.linspace(40.0, 55.0, 6)
    lon = np.linspace(-95.0, -75.0, 8)
    lon2, lat2 = np.meshgrid(lon, lat)
    data = np.zeros((time.size, level.size, lat.size, lon.size))
    for it in range(time.size):
        for il in range(level.size):
            data[it, il] = 0.2 * lat2 + 0.01 * level[il] + 0.1 * time[it]
    return xr.Dataset(
        {
            "TT": (
                ["time", "level", "y", "x"],
                data,
                {"fst_nomvar": "TT", "units": "celsius", "grtyp": "L"},
            )
        },
        coords={
            "time": time,
            "level": level,
            "lat": (("y", "x"), lat2),
            "lon": (("y", "x"), lon2),
        },
    )


def test_batch_2x3_paths(tmp_path: Path) -> None:
    ds = _cube()
    template = str(tmp_path / "TT_{lead:03d}_{level}.png")
    paths = cv.batch(
        ds,
        {"kind": "map", "var": "TT", "coastlines": False},
        dims=["time", "level"],
        out_dir=template,
        workers=1,
    )
    assert len(paths) == 6
    for p in paths:
        assert p.is_file()
        assert p.stat().st_size > 0


def test_batch_workers_2(tmp_path: Path) -> None:
    ds = _cube()
    template = str(tmp_path / "w_{time}_{level}.png")
    paths = cv.batch(
        ds,
        {"kind": "map", "var": "TT", "coastlines": False},
        dims=["time", "level"],
        out_dir=template,
        workers=2,
    )
    assert len(paths) == 6


def test_batch_collects_failures(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    ds = _cube()
    template = str(tmp_path / "f_{time}_{level}.png")
    real = batch_mod._run_one

    def flaky(data, spec, path, backend):
        # fail the first job (time=0, level=850)
        if "0_850" in path or path.endswith("0_850.png"):
            raise RuntimeError("injected failure")
        return real(data, spec, path, backend)

    monkeypatch.setattr(batch_mod, "_run_one", flaky)
    with pytest.raises(BatchError) as ei:
        cv.batch(
            ds,
            {"kind": "map", "var": "TT", "coastlines": False},
            dims=["time", "level"],
            out_dir=template,
            workers=1,
        )
    err = ei.value
    assert len(err.failures) == 1
    assert len(err.paths) == 5
    assert all(p.is_file() for p in err.paths)


def test_batch_requires_placeholders(tmp_path: Path) -> None:
    ds = _cube()
    with pytest.raises(ValueError, match="placeholders"):
        cv.batch(
            ds,
            {"kind": "map", "var": "TT", "coastlines": False},
            dims=["time"],
            out_dir=str(tmp_path / "fixed.png"),
        )
