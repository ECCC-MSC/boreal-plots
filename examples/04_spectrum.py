#!/usr/bin/env python3
"""Interim DIY spectrum (numpy FFT — not boreal-stat)."""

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
    lat = np.linspace(40, 60, 32)
    lon = np.linspace(-100, -60, 64)
    lon2, lat2 = np.meshgrid(lon, lat)
    da = xr.DataArray(
        np.sin(3 * np.deg2rad(lon2)) + 0.2 * lat2,
        dims=("lat", "lon"),
        coords={"lat": lat, "lon": lon},
        name="TT",
        attrs={"fst_nomvar": "TT", "units": "celsius"},
    )
    path = OUT / "04_spectrum.png"
    fig = cv.plot(
        da,
        {
            "kind": "spectrum",
            "k_ref_slope": -3.0,
            "savefig": {"path": str(path), "dpi": 100},
        },
    )
    plt.close(fig)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
