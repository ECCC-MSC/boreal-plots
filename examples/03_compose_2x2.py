#!/usr/bin/env python3
"""Four-panel compose example (synthetic Dataset)."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import xarray as xr

import boreal.plots as cv

OUT = Path(__file__).resolve().parents[1] / "out" / "examples"
ROOT = Path(__file__).resolve().parents[1]
OUT.mkdir(parents=True, exist_ok=True)


def main() -> None:
    lat = np.linspace(40, 60, 20)
    lon = np.linspace(-100, -60, 30)
    lon2, lat2 = np.meshgrid(lon, lat)
    tt = 0.3 * (lat2 - 50) + 5 * np.sin(np.deg2rad(lon2))
    ds = xr.Dataset(
        {
            "TT": (["lat", "lon"], tt, {"fst_nomvar": "TT", "units": "celsius"}),
            "WSPEED": (["lat", "lon"], np.abs(tt) + 5, {"fst_nomvar": "UV", "units": "m/s"}),
            "PN": (["lat", "lon"], 1010 + tt, {"fst_nomvar": "PN", "units": "hPa"}),
            "GZ": (["lat", "lon"], 5600 + 10 * tt, {"fst_nomvar": "GZ", "units": "dam"}),
            "UU": (["lat", "lon"], np.full_like(tt, 5.0), {"fst_nomvar": "UU", "units": "m/s"}),
            "VV": (["lat", "lon"], np.full_like(tt, 2.0), {"fst_nomvar": "VV", "units": "m/s"}),
        },
        coords={"lat": lat, "lon": lon},
    )
    yaml_path = ROOT / "examples" / "four_panel.yaml"
    path = OUT / "03_compose_2x2.png"
    if yaml_path.is_file():
        fig = cv.compose(ds, yaml_path, savefig={"path": str(path), "dpi": 100})
    else:
        fig = cv.compose(
            ds,
            [
                {"kind": "map", "var": "TT", "coastlines": False},
                {"kind": "map", "var": "WSPEED", "coastlines": False},
                {"kind": "map", "var": "PN", "coastlines": False},
                {"kind": "map", "var": "GZ", "coastlines": False},
            ],
            layout="2x2",
            savefig={"path": str(path), "dpi": 100},
        )
    plt.close(fig)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
