"""JSON-lines stdio worker for TUI plotting (used by fstray)."""

from __future__ import annotations

import argparse
import base64
import contextlib
import io
import json
import os
import sys
import time
from collections import OrderedDict
from typing import Any, TextIO

import matplotlib

matplotlib.use("Agg")

import boreal.colormaps as cmc
import boreal.io as bio
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from boreal.io.xarray.coords import build_horizontal_coords
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from boreal.plots import __version__

_CACHE_MAX = 8
_COORD_CACHE_MAX = 16
_scan_cache: OrderedDict[tuple[str, int, int], Any] = OrderedDict()
_coord_cache: OrderedDict[tuple[Any, ...], tuple[np.ndarray, np.ndarray, bool]] = OrderedDict()

_META_NOMVARS = frozenset({">>", "^^", "^>", "HY", "!!", "!!SF", "LA", "LO"})

_CURATED_CMAPS = [
    "auto",
    "TEMPERATURE-LINEAR",
    "PRECIPITATION-LINEAR",
    "WIND-SPEED-LINEAR",
    "viridis",
    "RdBu_r",
    "plasma",
    "coolwarm",
]


def _file_sig(path: str) -> tuple[str, int, int]:
    st = os.stat(path)
    return (os.path.abspath(path), int(st.st_mtime_ns), int(st.st_size))


def _get_scan(path: str) -> Any:
    key = _file_sig(path)
    if key in _scan_cache:
        _scan_cache.move_to_end(key)
        return _scan_cache[key]
    idx = bio.scan(path)
    _scan_cache[key] = idx
    if len(_scan_cache) > _CACHE_MAX:
        _scan_cache.popitem(last=False)
    return idx


def _norm_str(val: Any) -> str:
    return str(val or "").strip().upper()


def _find_row_index(idx: Any, req: dict[str, Any]) -> int:
    nomvar = _norm_str(req.get("nomvar"))
    if not nomvar:
        raise ValueError("Missing required 'nomvar' in render request")

    addr = req.get("addr")
    rows = idx.rows
    if addr is not None:
        addr_i = int(addr)
        for i, row in enumerate(rows):
            if int(row.get("addr", -1)) == addr_i and _norm_str(row.get("nomvar")) == nomvar:
                return i

    # Fallback: match nomvar + any provided metadata discriminators
    checks = []
    for key in ("ip1", "ip2", "ip3", "datev"):
        if req.get(key) is not None:
            checks.append((key, int(req[key])))
    str_checks = []
    for key in ("etiket", "typvar"):
        if req.get(key) is not None:
            str_checks.append((key, _norm_str(req[key])))

    best_i: int | None = None
    best_score = -1
    for i, row in enumerate(rows):
        if _norm_str(row.get("nomvar")) != nomvar:
            continue
        score = 0
        ok = True
        for key, target in checks:
            if row.get(key) is not None and int(row[key]) == target:
                score += 1
            elif row.get(key) is not None:
                ok = False
                break
        if not ok:
            continue
        for key, target in str_checks:
            if _norm_str(row.get(key)) == target:
                score += 1
            else:
                ok = False
                break
        if ok and score > best_score:
            best_score = score
            best_i = i

    if best_i is not None:
        return best_i
    raise KeyError(f"Record {nomvar!r} not found in {req.get('path')}")


def _to_float_array(arr: np.ndarray) -> np.ndarray:
    data = np.asarray(arr)
    if np.iscomplexobj(data):
        return np.abs(data).astype(np.float64, copy=False)
    if data.dtype.kind not in ("b", "i", "u", "f"):
        raise ValueError(f"Non-numeric record dtype {data.dtype!r} cannot be plotted")
    return np.asarray(data, dtype=np.float64)


def _compute_stats(arr: np.ndarray) -> dict[str, Any]:
    data = _to_float_array(arr)
    total = data.size
    if total == 0:
        return {"min": None, "max": None, "mean": None, "nan_pct": 100.0}
    finite = np.isfinite(data)
    n_finite = int(np.count_nonzero(finite))
    nan_pct = 100.0 * (total - n_finite) / total
    if n_finite == 0:
        return {"min": None, "max": None, "mean": None, "nan_pct": nan_pct}
    vals = data[finite]
    return {
        "min": float(np.min(vals)),
        "max": float(np.max(vals)),
        "mean": float(np.mean(vals)),
        "nan_pct": float(nan_pct),
    }


def _resolve_fast_cmap(nomvar: str, cmap_req: str | None) -> tuple[Any, Any, str]:
    """Return (mpl_cmap, mpl_norm, display_name)."""
    if cmap_req and cmap_req != "auto":
        try:
            c = cmc[cmap_req]
            return c.mpl, getattr(c, "norm", None), c.name
        except (KeyError, AttributeError, ValueError):
            pass
        try:
            c = cmc.get(cmap_req)
            return c.mpl, getattr(c, "norm", None), c.name
        except Exception:
            pass
        return plt.get_cmap(cmap_req), None, cmap_req

    try:
        c = cmc.get(nomvar)
        return c.mpl, getattr(c, "norm", None), c.name
    except Exception:
        return plt.get_cmap("viridis"), None, "viridis"


def _clamp_dims(req: dict[str, Any]) -> tuple[int, int]:
    w = int(req.get("width_px") or 960)
    h = int(req.get("height_px") or 540)
    return max(200, min(2400, w)), max(150, min(1600, h))


def _make_snippet(
    path: str,
    nomvar: str,
    cmap: str | None,
    *,
    ip1: Any = None,
    ip2: Any = None,
    mode: str = "map",
) -> str:
    cmap_arg = f", cmap={cmap!r}" if cmap and cmap != "auto" else ""
    sel_note = f"  # mode={mode}, ip1={ip1}, ip2={ip2}"
    return (
        "import boreal.io as bio, boreal.plots as bp\n"
        f"ds_list = bio.open_fst({path!r}, chunks=False)\n"
        "ds = ds_list[0]\n"
        f"fig = bp.quick_map(ds, var={nomvar!r}{cmap_arg}){sel_note}"
    )


def _render_fast(req: dict[str, Any], path: str, w_px: int, h_px: int) -> dict[str, Any]:
    idx = _get_scan(path)
    row_i = _find_row_index(idx, req)
    row = idx.rows[row_i]
    rec = bio.read_record(idx, row_i)
    arr = np.asarray(rec.values)
    nomvar = str(row.get("nomvar") or req.get("nomvar") or "").strip()

    if arr.ndim != 2 or arr.shape[0] <= 1 or arr.shape[1] <= 1:
        raise ValueError(f"Record {nomvar} is {tuple(arr.shape)} (1D/descriptor), not a 2D plottable field")

    data = _to_float_array(arr)
    cmap_req = req.get("cmap")
    mpl_cmap, mpl_norm, cmap_name = _resolve_fast_cmap(nomvar, cmap_req)
    stats = _compute_stats(data)

    ratio = data.shape[0] / data.shape[1]
    aspect = "equal" if 0.35 <= ratio <= 3.0 else "auto"

    dpi = 100.0
    fig = Figure(figsize=(w_px / dpi, h_px / dpi), dpi=dpi, facecolor="#11151c")
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111)
    ax.set_facecolor("#11151c")
    im = ax.imshow(
        data.T,
        origin="lower",
        aspect=aspect,
        cmap=mpl_cmap,
        norm=mpl_norm,
        interpolation="nearest",
    )
    ip1 = row.get("ip1", "")
    ip2 = row.get("ip2", "")
    title = f"{nomvar}  ·  {arr.shape[0]}x{arr.shape[1]}  ·  ip1={ip1}  ip2={ip2}"
    ax.set_title(title, color="#e6edf3", fontsize=10, pad=6)
    ax.tick_params(colors="#9aa7b8", labelsize=8)
    for spine in ax.spines.values():
        spine.set_edgecolor("#2c3442")
    cbar = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
    cbar.ax.tick_params(colors="#9aa7b8", labelsize=8)
    cbar.outline.set_edgecolor("#2c3442")
    fig.tight_layout(pad=0.5)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor=fig.get_facecolor())
    plt.close(fig)

    return {
        "mode": "fast",
        "title": title,
        "cmap": cmap_name,
        "shape": [int(arr.shape[0]), int(arr.shape[1])],
        "stats": stats,
        "snippet": _make_snippet(path, nomvar, cmap_req, ip1=ip1, ip2=ip2, mode="fast"),
        "png_b64": base64.b64encode(buf.getvalue()).decode("ascii"),
    }


def _get_coords(path: str, row: dict[str, Any], idx: Any) -> tuple[np.ndarray, np.ndarray, bool]:
    """Return ``(lon, lat, is_1d_rectilinear)`` for ``row``'s grid, cached."""
    sig = _file_sig(path)
    grtyp = str(row.get("grtyp") or "").strip().upper()
    ni = int(row.get("ni") or 0)
    nj = int(row.get("nj") or 0)
    ig1 = int(row.get("ig1") or 0)
    ig2 = int(row.get("ig2") or 0)
    ig3 = int(row.get("ig3") or 0)
    ig4 = int(row.get("ig4") or 0)
    key = (sig, grtyp, ni, nj, ig1, ig2, ig3, ig4)

    if key in _coord_cache:
        _coord_cache.move_to_end(key)
        return _coord_cache[key]

    grid_id = f"{ig1}_{ig2}_{ig3}_{ig4}"
    row_copy = dict(row)
    row_copy["grid"] = grid_id
    group_df = pd.DataFrame([row_copy])

    meta_rows = []
    for r in idx.rows:
        if _norm_str(r.get("nomvar")) in _META_NOMVARS:
            rc = dict(r)
            rc["grid"] = f"{r.get('ig1', 0)}_{r.get('ig2', 0)}_{r.get('ig3', 0)}_{r.get('ig4', 0)}"
            meta_rows.append(rc)
    meta_df = pd.DataFrame(meta_rows) if meta_rows else pd.DataFrame(columns=group_df.columns)

    coords = build_horizontal_coords(
        group_df,
        meta_df,
        ni=ni,
        nj=nj,
        grtyp=grtyp,
        grid=grid_id,
        wrap_lon=True,
    )
    lat_da = coords.get("lat")
    lon_da = coords.get("lon")
    if lat_da is None or lon_da is None:
        raise RuntimeError(f"non-geographic grid grtyp={grtyp or '?'}")

    lat = np.asarray(lat_da.values, dtype=np.float64)
    lon = np.asarray(lon_da.values, dtype=np.float64)
    is_1d = lon.ndim == 1 and lat.ndim == 1
    res = (lon, lat, is_1d)

    _coord_cache[key] = res
    if len(_coord_cache) > _COORD_CACHE_MAX:
        _coord_cache.popitem(last=False)
    return res


def _circular_mean_lon(lon: np.ndarray) -> float:
    rad = np.deg2rad(lon[np.isfinite(lon)])
    if rad.size == 0:
        return 0.0
    return float(np.rad2deg(np.arctan2(np.mean(np.sin(rad)), np.mean(np.cos(rad)))))


def _transform_to_proj(proj: Any, lon: np.ndarray, lat: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    lon_c = np.asarray(lon, dtype=np.float64).copy()
    lat_c = np.asarray(lat, dtype=np.float64).copy()
    pole = np.abs(lat_c) >= 90.0 - 1e-5
    if np.any(pole):
        lon_c[pole] = 0.0
        lat_c[pole] = np.sign(lat_c[pole]) * 90.0
    pts = proj.transform_points(ccrs.PlateCarree(), lon_c.ravel(), lat_c.ravel())
    return pts[:, 0].reshape(lon_c.shape), pts[:, 1].reshape(lat_c.shape)


def _mask_coord_seams(lon: np.ndarray, lat: np.ndarray, data: np.ndarray, *, jump_deg: float = 180.0) -> np.ndarray:
    """Mask cells spanning dateline/Yin-Yang seam jumps along axis=0 and axis=1."""
    d = data.copy()
    if lon.ndim == 2 and d.shape == lon.shape:
        if lon.shape[1] >= 2:
            jump1 = (np.abs(np.diff(lon, axis=1)) > jump_deg) | (np.abs(np.diff(lat, axis=1)) > jump_deg / 2.0)
            if np.any(jump1):
                d[:, :-1] = np.where(jump1, np.nan, d[:, :-1])
                d[:, 1:] = np.where(jump1, np.nan, d[:, 1:])
        if lon.shape[0] >= 2:
            jump0 = (np.abs(np.diff(lon, axis=0)) > jump_deg) | (np.abs(np.diff(lat, axis=0)) > jump_deg / 2.0)
            if np.any(jump0):
                d[:-1, :] = np.where(jump0, np.nan, d[:-1, :])
                d[1:, :] = np.where(jump0, np.nan, d[1:, :])
    return d


def _render_map(req: dict[str, Any], path: str, w_px: int, h_px: int) -> dict[str, Any]:
    idx = _get_scan(path)
    row_i = _find_row_index(idx, req)
    row = idx.rows[row_i]
    rec = bio.read_record(idx, row_i)
    arr = np.asarray(rec.values)
    nomvar = str(row.get("nomvar") or req.get("nomvar") or "").strip()
    grtyp = str(row.get("grtyp") or "").strip().upper()

    if arr.ndim != 2 or arr.shape[0] <= 1 or arr.shape[1] <= 1:
        raise ValueError(f"Record {nomvar} is {tuple(arr.shape)} (1D/descriptor), not a 2D plottable field")

    data_raw = _to_float_array(arr)
    try:
        lon, lat, is_1d = _get_coords(path, row, idx)
    except Exception as exc:
        raise RuntimeError(f"Map mode unavailable for {nomvar} ({exc}); press m for Fast mode") from exc

    if not np.all(np.isfinite(lon)) or not np.all(np.isfinite(lat)):
        raise RuntimeError(f"Map mode unavailable for {nomvar} (non-finite coordinates); press m for Fast mode")

    data = data_raw.T
    cmap_req = req.get("cmap")
    mpl_cmap, mpl_norm, cmap_name = _resolve_fast_cmap(nomvar, cmap_req)
    stats = _compute_stats(data_raw)

    plate = ccrs.PlateCarree()
    if grtyp == "N":
        proj = ccrs.NorthPolarStereo(central_longitude=_circular_mean_lon(lon))
    elif grtyp == "S":
        proj = ccrs.SouthPolarStereo(central_longitude=_circular_mean_lon(lon))
    elif (
        not is_1d
        and lon.ndim == 2
        and (np.any(np.abs(np.diff(lon, axis=1)) > 90.0) or np.any(np.abs(np.diff(lon, axis=0)) > 90.0))
    ):
        proj = ccrs.PlateCarree(central_longitude=_circular_mean_lon(lon))
    else:
        proj = plate

    dpi = 100.0
    fig = Figure(figsize=(w_px / dpi, h_px / dpi), dpi=dpi, facecolor="#11151c")
    FigureCanvasAgg(fig)
    ax = fig.add_subplot(111, projection=proj)
    ax.set_facecolor("#162333")
    ax.add_feature(cfeature.OCEAN, facecolor="#162333", edgecolor="none", zorder=0)
    ax.add_feature(cfeature.LAND, facecolor="#222a36", edgecolor="none", zorder=1)

    if is_1d:
        x = lon.copy()
        y = lat.copy()
        d = data
        if x.size >= 2 and d.shape[1] == x.size:
            x_wrap = (x + 180.0) % 360.0 - 180.0
            if abs(x_wrap[0] - x_wrap[-1]) < 1e-4:
                x = x[:-1]
                d = d[:, :-1]
        x = (x + 180.0) % 360.0 - 180.0
        order = np.argsort(x)
        x = x[order]
        d = d[:, order]
        if y.size >= 2 and y[0] > y[-1]:
            y = y[::-1]
            d = d[::-1, :]
        lon_min, lon_max = float(np.nanmin(x)), float(np.nanmax(x))
        lat_min, lat_max = float(np.nanmin(y)), float(np.nanmax(y))
        if not np.isfinite([lon_min, lon_max, lat_min, lat_max]).all():
            plt.close(fig)
            raise RuntimeError(f"Map mode unavailable for {nomvar} (degenerate coordinates)")
        pcm = ax.pcolormesh(
            x,
            y,
            np.ma.masked_invalid(d),
            transform=plate,
            shading="nearest",
            cmap=mpl_cmap,
            norm=mpl_norm,
            zorder=2,
        )
        if (lon_max - lon_min) >= 355.0 and (lat_max - lat_min) >= 170.0:
            ax.set_global()
        else:
            dx = max((lon_max - lon_min) * 0.02, 0.5)
            dy = max((lat_max - lat_min) * 0.02, 0.5)
            ax.set_extent(
                [
                    max(lon_min - dx, -180.0),
                    min(lon_max + dx, 180.0),
                    max(lat_min - dy, -90.0),
                    min(lat_max + dy, 90.0),
                ],
                crs=plate,
            )
    elif proj is not plate:
        x, y = _transform_to_proj(proj, lon, lat)
        if not np.any(np.isfinite(x)) or not np.any(np.isfinite(y)):
            plt.close(fig)
            raise RuntimeError(f"Map mode unavailable for {nomvar} (projected coords non-finite)")
        d = _mask_coord_seams(x, y, data) if isinstance(proj, ccrs.PlateCarree) else data
        pcm = ax.pcolormesh(
            x,
            y,
            np.ma.masked_invalid(d),
            shading="nearest",
            cmap=mpl_cmap,
            norm=mpl_norm,
            zorder=2,
        )
        xmin, xmax = float(np.nanmin(x)), float(np.nanmax(x))
        ymin, ymax = float(np.nanmin(y)), float(np.nanmax(y))
        if not np.isfinite([xmin, xmax, ymin, ymax]).all() or xmax <= xmin or ymax <= ymin:
            plt.close(fig)
            raise RuntimeError(f"Map mode unavailable for {nomvar} (degenerate projected extent)")
        dx = max((xmax - xmin) * 0.03, 1e-3)
        dy = max((ymax - ymin) * 0.03, 1e-3)
        ax.set_extent([xmin - dx, xmax + dx, ymin - dy, ymax + dy], crs=proj)
    else:
        d = _mask_coord_seams(lon, lat, data)
        lon_min, lon_max = float(np.nanmin(lon)), float(np.nanmax(lon))
        lat_min, lat_max = float(np.nanmin(lat)), float(np.nanmax(lat))
        if not np.isfinite([lon_min, lon_max, lat_min, lat_max]).all():
            plt.close(fig)
            raise RuntimeError(f"Map mode unavailable for {nomvar} (degenerate coordinates)")
        pcm = ax.pcolormesh(
            lon,
            lat,
            np.ma.masked_invalid(d),
            transform=plate,
            shading="nearest",
            cmap=mpl_cmap,
            norm=mpl_norm,
            zorder=2,
        )
        dx = max((lon_max - lon_min) * 0.03, 0.5)
        dy = max((lat_max - lat_min) * 0.03, 0.5)
        ax.set_extent(
            [max(lon_min - dx, -180.0), min(lon_max + dx, 180.0), max(lat_min - dy, -90.0), min(lat_max + dy, 90.0)],
            crs=plate,
        )

    ax.coastlines(linewidth=0.7, color="#d0d7de", zorder=4)
    ax.add_feature(cfeature.BORDERS, linewidth=0.35, edgecolor="#7d8999", zorder=4)
    for spine in ax.spines.values():
        spine.set_edgecolor("#2c3442")
    with contextlib.suppress(Exception):
        gl = ax.gridlines(draw_labels=True, linewidth=0.4, color="#3b4659", alpha=0.55)
        gl.top_labels = False
        gl.right_labels = False
        gl.xlabel_style = {"size": 8, "color": "#9aa7b8"}
        gl.ylabel_style = {"size": 8, "color": "#9aa7b8"}

    ip1 = row.get("ip1", "")
    ip2 = row.get("ip2", "")
    title = f"{nomvar}  ·  {arr.shape[0]}x{arr.shape[1]}  ·  ip1={ip1}  ip2={ip2}"
    ax.set_title(title, color="#e6edf3", fontsize=10, pad=6)

    cbar = fig.colorbar(pcm, ax=ax, fraction=0.035, pad=0.02)
    cbar.ax.tick_params(colors="#9aa7b8", labelsize=8)
    cbar.outline.set_edgecolor("#2c3442")
    fig.tight_layout(pad=0.5)

    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor=fig.get_facecolor())
    plt.close(fig)

    return {
        "mode": "map",
        "title": title,
        "cmap": cmap_name,
        "shape": [int(arr.shape[0]), int(arr.shape[1])],
        "stats": stats,
        "snippet": _make_snippet(path, nomvar, cmap_req, ip1=ip1, ip2=ip2, mode="map"),
        "png_b64": base64.b64encode(buf.getvalue()).decode("ascii"),
    }


def handle_request(req: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """Process one JSON request dict; return (response_dict, should_exit)."""
    req_id = req.get("id", 0)
    op = req.get("op")
    try:
        if op == "ping":
            return (
                {
                    "id": req_id,
                    "ok": True,
                    "version": __version__,
                    "cmaps": _CURATED_CMAPS,
                },
                False,
            )
        if op == "quit":
            return ({"id": req_id, "ok": True}, True)
        if op == "render":
            t0 = time.monotonic()
            path = str(req.get("path") or "")
            if not path:
                raise ValueError("Missing required 'path'")
            mode = str(req.get("mode") or "fast").lower()
            w_px, h_px = _clamp_dims(req)
            with contextlib.redirect_stdout(sys.stderr):
                if mode == "fast":
                    payload = _render_fast(req, path, w_px, h_px)
                elif mode == "map":
                    payload = _render_map(req, path, w_px, h_px)
                else:
                    raise ValueError(f"Unknown render mode {mode!r}; expected 'fast' or 'map'")
            elapsed_ms = int((time.monotonic() - t0) * 1000)
            return ({"id": req_id, "ok": True, "render_ms": elapsed_ms, **payload}, False)
        raise ValueError(f"Unknown op {op!r}")
    except Exception as exc:
        return ({"id": req_id, "ok": False, "error": str(exc)}, False)


def serve_stream(in_stream: TextIO, out_stream: TextIO) -> None:
    """Serve JSON-lines requests from ``in_stream`` to ``out_stream``."""
    with contextlib.redirect_stdout(sys.stderr):
        for raw_line in in_stream:
            line = raw_line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
                if not isinstance(req, dict):
                    raise ValueError("Request must be a JSON object")
                resp, should_exit = handle_request(req)
            except Exception as exc:
                resp, should_exit = {"id": 0, "ok": False, "error": str(exc)}, False
            out_stream.write(json.dumps(resp) + "\n")
            out_stream.flush()
            if should_exit:
                break


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="boreal-plots", description="Boreal plots CLI / TUI worker")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("serve", help="Run JSON-lines plotting worker on stdio")
    args = parser.parse_args(argv)
    if args.command in (None, "serve"):
        serve_stream(sys.stdin, sys.stdout)
        return 0
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
