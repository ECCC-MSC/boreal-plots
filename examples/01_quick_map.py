#!/usr/bin/env python3
"""Synthetic TT quick_map example."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import xarray as xr

import boreal.plots as cv

OUT = Path(__file__).resolve().parents[1] / "out" / "examples"
OUT.mkdir(parents=True, exist_ok=True)


def main() -> None:
    lat = np.linspace(40, 60, 24)
    lon = np.linspace(-100, -60, 36)
    lon2, lat2 = np.meshgrid(lon, lat)
    da = xr.DataArray(
        0.3 * (lat2 - 50) + 5 * np.sin(np.deg2rad(lon2)),
        dims=("lat", "lon"),
        coords={"lat": lat, "lon": lon},
        name="TT",
        attrs={"fst_nomvar": "TT", "units": "celsius"},
    )
    path = OUT / "01_quick_map.png"
    fig = cv.quick_map(da, coastlines=True, savefig={"path": str(path), "dpi": 100})
    plt.close(fig)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
