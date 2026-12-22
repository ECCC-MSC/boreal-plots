#!/usr/bin/env python3
"""Render synthetic demo maps into out/artifacts/ (local; gitignored)."""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import numpy as np
import xarray as xr

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out" / "artifacts"


def _latlon_tt(*, nlat: int = 48, nlon: int = 72) -> xr.DataArray:
    lat = np.linspace(35.0, 70.0, nlat)
    lon = np.linspace(-140.0, -50.0, nlon)
    lon2, lat2 = np.meshgrid(lon, lat)
    data = 0.35 * (lat2 - 50.0) + 8.0 * np.sin(np.deg2rad(lon2 + 90.0))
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


def _u_stack(*, yin_ny: int = 40, nx: int = 60) -> xr.DataArray:
    ny = yin_ny * 2
    lat = np.linspace(-60.0, 60.0, ny)
    lon = np.linspace(-30.0, 150.0, nx)
    lon2, lat2 = np.meshgrid(lon, lat)
    data = 0.2 * lat2 + 5.0 * np.cos(np.deg2rad(lon2))
    return xr.DataArray(
        data,
        dims=("y", "x"),
        coords={"lat": (("y", "x"), lat2), "lon": (("y", "x"), lon2)},
        name="TT",
        attrs={
            "fst_nomvar": "TT",
            "long_name": "Air temperature",
            "units": "celsius",
            "grtyp": "U",
            "yin_ny": yin_ny,
        },
    )


def _overlay_dataset(*, nlat: int = 48, nlon: int = 72) -> xr.Dataset:
    lat = np.linspace(35.0, 70.0, nlat)
    lon = np.linspace(-140.0, -50.0, nlon)
    lon2, lat2 = np.meshgrid(lon, lat)
    tt = 0.35 * (lat2 - 50.0) + 8.0 * np.sin(np.deg2rad(lon2 + 90.0))
    # Closed high/low so isolines read as real contours (not zonal wrap lookalikes)
    gz = (
        5600.0
        + 80.0 * (lat2 - 50.0) / 10.0
        + 120.0 * np.exp(-(((lat2 - 52.0) / 6.0) ** 2 + ((lon2 + 95.0) / 10.0) ** 2))
        - 100.0 * np.exp(-(((lat2 - 45.0) / 5.0) ** 2 + ((lon2 + 70.0) / 8.0) ** 2))
    )
    uu = 5.0 + 0.1 * (lat2 - 50.0)
    vv = 2.0 + 0.05 * (lon2 + 95.0)
    return xr.Dataset(
        {
            "TT": (
                ["y", "x"],
                tt,
                {"fst_nomvar": "TT", "units": "celsius", "long_name": "Air temperature", "grtyp": "L"},
            ),
            "GZ": (
                ["y", "x"],
                gz,
                {"fst_nomvar": "GZ", "units": "dam", "long_name": "Geopotential height", "grtyp": "L"},
            ),
            "UU": (["y", "x"], uu, {"fst_nomvar": "UU", "units": "m/s", "grtyp": "L"}),
            "VV": (["y", "x"], vv, {"fst_nomvar": "VV", "units": "m/s", "grtyp": "L"}),
        },
        coords={"lat": (("y", "x"), lat2), "lon": (("y", "x"), lon2)},
    )


def _sounding_profile() -> xr.Dataset:
    p = np.array([1000.0, 925.0, 850.0, 700.0, 500.0, 400.0, 300.0, 250.0, 200.0, 150.0])
    tt = np.array([22.0, 18.0, 12.0, 2.0, -15.0, -28.0, -42.0, -50.0, -55.0, -58.0])
    td = tt - np.array([4.0, 5.0, 7.0, 10.0, 12.0, 14.0, 16.0, 18.0, 20.0, 22.0])
    uu = np.linspace(3.0, 35.0, p.size)
    vv = np.linspace(0.0, 15.0, p.size)
    return xr.Dataset(
        {
            "TT": ("pressure", tt, {"fst_nomvar": "TT", "units": "celsius"}),
            "TD": ("pressure", td, {"fst_nomvar": "TD", "units": "celsius"}),
            "UU": ("pressure", uu, {"fst_nomvar": "UU", "units": "m/s"}),
            "VV": ("pressure", vv, {"fst_nomvar": "VV", "units": "m/s"}),
        },
        coords={"pressure": ("pressure", p, {"units": "hPa"})},
    )


def main() -> int:
    import boreal.plots as cv
    from boreal.plots.plots.sounding import plot_sounding_pair

    OUT.mkdir(parents=True, exist_ok=True)
    da = _latlon_tt()
    jobs = [
        (
            "tt_latlon_geomet.png",
            da,
            {"kind": "map", "coastlines": True},
        ),
        (
            "tt_latlon_no_coast.png",
            da,
            {"kind": "map", "coastlines": False, "title": "TT synthetic (no coasts)"},
        ),
        (
            "tt_u_yin.png",
            _u_stack(),
            {"kind": "map", "subgrid": "yin", "coastlines": True},
        ),
        (
            "tt_u_yang.png",
            _u_stack(),
            {"kind": "map", "subgrid": "yang", "coastlines": True},
        ),
        (
            "tt_u_both.png",
            _u_stack(),
            {"kind": "map", "subgrid": "both", "coastlines": True},
        ),
    ]

    written: list[Path] = []
    import matplotlib.pyplot as plt

    for name, field, spec in jobs:
        path = OUT / name
        spec = {**spec, "savefig": {"path": str(path), "dpi": 120}}
        fig = cv.plot(field, spec)
        plt.close(fig)
        written.append(path)
        print(f"wrote {path} ({path.stat().st_size} bytes)")

    # Overlays: TT fill + GZ isolines + UV barbs
    ov_path = OUT / "tt_gz_isolines_barbs.png"
    fig = cv.plot(
        _overlay_dataset(),
        {
            "kind": "map",
            "var": "TT",
            "coastlines": True,
            "overlays": [
                {"type": "isolines", "var": "GZ", "levels": 12, "color": "k"},
                {"type": "barbs", "u": "UU", "v": "VV", "stride": 6},
            ],
            "savefig": {"path": str(ov_path), "dpi": 120},
        },
    )
    plt.close(fig)
    written.append(ov_path)
    print(f"wrote {ov_path} ({ov_path.stat().st_size} bytes)")

    # Compose 2x2
    compose_path = OUT / "compose_2x2.png"
    fig = cv.compose(
        _overlay_dataset(),
        [
            {"kind": "map", "var": "TT", "coastlines": True},
            {
                "kind": "map",
                "var": "TT",
                "coastlines": True,
                "overlays": [{"type": "barbs", "u": "UU", "v": "VV", "stride": 8}],
            },
            {
                "kind": "map",
                "var": "GZ",
                "coastlines": True,
                "overlays": [{"type": "isolines", "levels": 10}],
            },
            {"kind": "map", "var": "GZ", "coastlines": True},
        ],
        layout="2x2",
        suptitle="Compose 2x2",
        panel_labels=False,
        savefig={"path": str(compose_path), "dpi": 140},
    )
    plt.close(fig)
    written.append(compose_path)
    print(f"wrote {compose_path} ({compose_path.stat().st_size} bytes)")

    # Sounding pair
    snd_path = OUT / "sounding_tephi_hodo.png"
    fig = plot_sounding_pair(
        _sounding_profile(),
        cv.normalize(
            {
                "kind": "tephigram",
                "p_top": 150.0,
                "colors_by_height": True,
                "savefig": {"path": str(snd_path), "dpi": 120},
            }
        ),
    )
    plt.close(fig)
    written.append(snd_path)
    print(f"wrote {snd_path} ({snd_path.stat().st_size} bytes)")

    # Best-effort HoloViz static export (may skip without selenium/chrome)
    hv_path = OUT / "tt_latlon_hv.png"
    try:
        cv.plot(
            da,
            {
                "kind": "map",
                "backend": "hv",
                "coastlines": False,
                "savefig": {"path": str(hv_path)},
            },
        )
        if hv_path.is_file():
            written.append(hv_path)
            print(f"wrote {hv_path} ({hv_path.stat().st_size} bytes)")
        else:
            alt = hv_path.with_suffix(".html")
            if alt.is_file():
                written.append(alt)
                print(f"wrote {alt}")
            else:
                print(f"hv export: no file at {hv_path} (skipped)")
    except Exception as exc:
        print(f"hv export skipped ({exc})")

    index = OUT / "README.md"
    lines = [
        "# Demo artifacts (local)",
        "",
        "Generated by `pixi run -e dev artifacts` / `make artifacts`.",
        "Directory is gitignored (`out/`). Re-run after plotting changes.",
        "",
        "| File | What |",
        "|------|------|",
    ]
    labels = {
        "tt_latlon_geomet.png": "Lat/lon TT, GeoMet TEMPERATURE-LINEAR, coasts (mpl)",
        "tt_latlon_no_coast.png": "Same field, coasts off, title override (mpl)",
        "tt_u_yin.png": "Synthetic U-grid, subgrid=yin (mpl)",
        "tt_u_yang.png": "Synthetic U-grid, subgrid=yang (mpl)",
        "tt_u_both.png": "Synthetic U-grid, subgrid=both (mpl dual panel)",
        "tt_gz_isolines_barbs.png": "TT fill + GZ isolines + UU/VV barbs via aether (mpl)",
        "compose_2x2.png": "Four-panel compose (mpl GridSpec)",
        "sounding_tephi_hodo.png": "DIY skew-T + hodograph pair (mpl; kind tephigram)",
        "tt_latlon_hv.png": "Lat/lon TT via backend=hv static export",
        "tt_latlon_hv.html": "Lat/lon TT via backend=hv HTML export",
    }
    for path in written:
        lines.append(f"| `{path.name}` | {labels.get(path.name, '')} |")
    lines.append("")
    index.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {index}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
