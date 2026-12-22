"""Map overlays via aether geometry (isolines / barbs / extrema)."""

from __future__ import annotations

import warnings
from typing import Any

import numpy as np
import xarray as xr
from aether import barbs as aether_barbs
from aether import extrema as aether_extrema
from aether import isolines as aether_isolines
from matplotlib.collections import LineCollection

from boreal.plots.grid import PlotReady
from boreal.plots.spec import PlotSpec


def _lookup_var(data: xr.Dataset | xr.DataArray, name: str) -> xr.DataArray:
    if isinstance(data, xr.DataArray):
        if data.name == name or data.attrs.get("fst_nomvar") == name:
            return data
        raise KeyError(f"DataArray is not {name!r}")
    if name in data:
        return data[name]
    matches = [n for n, da in data.data_vars.items() if str(da.attrs.get("fst_nomvar", "")) == name or n == name]
    if len(matches) == 1:
        return data[matches[0]]
    raise KeyError(f"Variable {name!r} not found; available={list(data.data_vars)}")


def _apply_sel(da: xr.DataArray, spec: PlotSpec) -> xr.DataArray:
    out = da
    if spec.sel:
        sel = {k: v for k, v in spec.sel.items() if k in out.coords or k in out.dims}
        if sel:
            out = out.sel(**sel)
    if spec.isel:
        isel = {k: v for k, v in spec.isel.items() if k in out.dims}
        if isel:
            out = out.isel(**isel)
    return out


def _squeeze_2d(da: xr.DataArray) -> xr.DataArray:
    squeeze_dims = [d for d in da.dims if da.sizes[d] == 1]
    if squeeze_dims:
        da = da.squeeze(squeeze_dims, drop=False)
    if da.ndim != 2:
        da = da.squeeze()
    if da.ndim != 2:
        raise ValueError(f"Overlay field must be 2-D, got dims={da.dims}")
    return da


def _slice_for_ready(da: xr.DataArray, ready: PlotReady) -> xr.DataArray:
    """Match U-grid panel slicing used by grid.prepare."""
    if ready.yin_ny is None:
        return da
    if ready.mode == "u_dual":
        return da
    yin_ny = ready.yin_ny
    y_dim = da.dims[0]
    if ready.subgrid == "yin":
        return da.isel({y_dim: slice(0, yin_ny)})
    if ready.subgrid == "yang":
        return da.isel({y_dim: slice(yin_ny, None)})
    return da


def resolve_overlay_field(
    data: xr.Dataset | xr.DataArray,
    fill: xr.DataArray,
    name: str | None,
    spec: PlotSpec,
    ready: PlotReady,
) -> xr.DataArray:
    if name is None:
        da = fill
    else:
        da = _lookup_var(data, name)
        da = _apply_sel(da, spec)
    da = _squeeze_2d(da)
    return _slice_for_ready(da, ready)


def levels_array(da: xr.DataArray, levels: Any) -> np.ndarray:
    if levels is None:
        levels = 10
    if isinstance(levels, int):
        vmin = float(np.nanmin(da.values))
        vmax = float(np.nanmax(da.values))
        if not np.isfinite(vmin) or not np.isfinite(vmax) or vmin == vmax:
            return np.array([vmin], dtype=float)
        return np.linspace(vmin, vmax, levels)
    arr = np.asarray(levels, dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        raise ValueError("overlay levels empty")
    return np.unique(arr)


def isoline_segments(iso: xr.Dataset, *, max_jump: float = 20.0) -> list[np.ndarray]:
    """CSR isolines → list of (N,2) lon/lat polylines with wrap / jump splits.

    Splits on classic dateline jumps (|Δlon| > 180) and on regional jumps
    larger than ``max_jump`` (degrees). Drops degenerate 2-point spans that
    are leftovers of over-aggressive aether ``simplify``.
    """
    segs: list[np.ndarray] = []
    n_lines = int(iso.sizes.get("n_lines", 0))
    for k in range(n_lines):
        sl = slice(int(iso.offsets.values[k]), int(iso.offsets.values[k + 1]))
        lon = np.asarray(iso.lon.values[sl], dtype=float)
        lat = np.asarray(iso.lat.values[sl], dtype=float)
        if lon.size < 2:
            continue
        dlon = np.abs(np.diff(lon))
        dlat = np.abs(np.diff(lat))
        cuts = np.where((dlon > 180.0) | (dlon > max_jump) | (dlat > max_jump))[0] + 1
        parts = np.split(np.column_stack([lon, lat]), cuts)
        closed = int(iso.closed.values[k]) == 1 and cuts.size == 0
        for part in parts:
            if part.shape[0] < 2:
                continue
            # Reject collapsed simplify artifacts (2 pts spanning the domain)
            if part.shape[0] == 2:
                span = float(np.hypot(part[1, 0] - part[0, 0], part[1, 1] - part[0, 1]))
                if span > max_jump:
                    continue
            # Drop near-zonal open contours that span most of a regional domain —
            # they read as "lon wrap" rulers cutting through closed highs/lows.
            lon_ptp = float(np.ptp(part[:, 0]))
            lat_ptp = float(np.ptp(part[:, 1]))
            if (not closed) and lon_ptp > 60.0 and lat_ptp < 2.5:
                continue
            if closed:
                part = np.vstack([part, part[0]])
            segs.append(part)
    return segs


def draw_overlays_mpl(
    ax: Any,
    data: xr.Dataset | xr.DataArray,
    fill: xr.DataArray,
    spec: PlotSpec,
    ready: PlotReady,
    *,
    transform: Any,
) -> None:
    """Draw PlotSpec overlays onto a cartopy axes via aether geometry."""
    for entry in spec.overlays:
        otype = entry["type"]
        if otype == "isolines":
            da = resolve_overlay_field(data, fill, entry.get("var"), spec, ready)
            levels = levels_array(da, entry.get("levels"))
            simplify = float(entry.get("simplify", 0.0))
            iso = aether_isolines(da, levels, simplify=simplify)
            segs = isoline_segments(iso)
            if segs:
                # Solid single color (default black) — meteorological contour look
                color = entry.get("color", "k")
                lc = LineCollection(
                    segs,
                    colors=color,
                    linewidths=float(entry.get("linewidth", 0.85)),
                    linestyles="solid",
                    transform=transform,
                    zorder=5,
                )
                ax.add_collection(lc)
        elif otype == "barbs":
            if not isinstance(data, xr.Dataset):
                raise ValueError("barbs overlay requires a Dataset with wind components")
            if entry.get("u") is not None:
                uu = resolve_overlay_field(data, fill, entry["u"], spec, ready)
                vv = resolve_overlay_field(data, fill, entry["v"], spec, ready)
                b = aether_barbs(uu=uu, vv=vv, stride=int(entry.get("stride", 8)))
            else:
                spd = resolve_overlay_field(data, fill, entry["speed"], spec, ready)
                direc = resolve_overlay_field(data, fill, entry["direction"], spec, ready)
                b = aether_barbs(
                    speed=spd,
                    direction=direc,
                    stride=int(entry.get("stride", 8)),
                )
            if int(b.sizes.get("n", 0)) > 0:
                # aether returns geographic EN components in knots — never raw grid UV
                ax.barbs(
                    b.lon.values,
                    b.lat.values,
                    b.u.values,
                    b.v.values,
                    length=float(entry.get("length", 6)),
                    pivot=str(entry.get("pivot", "tip")),
                    transform=transform,
                    zorder=6,
                    color=entry.get("color", "k"),
                )
        elif otype == "extrema":
            da = resolve_overlay_field(data, fill, entry.get("var"), spec, ready)
            kwargs: dict[str, Any] = {}
            if entry.get("min_prominence") is not None:
                kwargs["min_prominence"] = float(entry["min_prominence"])
            if entry.get("min_separation_m") is not None:
                kwargs["min_separation_m"] = float(entry["min_separation_m"])
            if entry.get("margin") is not None:
                kwargs["margin"] = int(entry["margin"])
            ext = aether_extrema(da, **kwargs)
            for k in range(int(ext.sizes.get("n", 0))):
                label = "H" if int(ext.kind.values[k]) == 1 else "L"
                color = "r" if label == "H" else "b"
                ax.text(
                    float(ext.lon.values[k]),
                    float(ext.lat.values[k]),
                    label,
                    transform=transform,
                    ha="center",
                    va="center",
                    fontsize=11,
                    fontweight="bold",
                    color=color,
                    zorder=7,
                    clip_on=True,
                )
        elif otype == "stream":
            if not spec.experimental:
                raise ValueError(
                    "stream overlay requires PlotSpec.experimental=True "
                    "(mpl streamplot MVP; see docs/plot-types/maps.md)"
                )
            if not isinstance(data, xr.Dataset):
                raise ValueError("stream overlay requires a Dataset with u/v")
            if ready.mode != "geo":
                warnings.warn("stream overlay skipped on u_dual panels", UserWarning, stacklevel=2)
                continue
            uu = resolve_overlay_field(data, fill, entry["u"], spec, ready)
            vv = resolve_overlay_field(data, fill, entry["v"], spec, ready)
            lon_c = uu.coords.get("lon", uu.coords.get("longitude"))
            lat_c = uu.coords.get("lat", uu.coords.get("latitude"))
            if lon_c is None or lat_c is None or lon_c.ndim != 1 or lat_c.ndim != 1:
                warnings.warn(
                    "stream overlay needs 1-D lat/lon coords (regular mesh); skipped",
                    UserWarning,
                    stacklevel=2,
                )
                continue
            lon1 = np.asarray(lon_c.values, dtype=float)
            lat1 = np.asarray(lat_c.values, dtype=float)
            u2 = np.asarray(uu.values, dtype=float)
            v2 = np.asarray(vv.values, dtype=float)
            # matplotlib streamplot: x=lon, y=lat in PlateCarree data coords
            density = float(entry.get("density", 1.0))
            ax.streamplot(
                lon1,
                lat1,
                u2,
                v2,
                transform=transform,
                density=density,
                color=entry.get("color", "0.2"),
                linewidth=float(entry.get("linewidth", 0.6)),
                zorder=5,
            )
        else:
            warnings.warn(f"Unknown overlay type {otype!r}", UserWarning, stacklevel=2)


def hv_isoline_paths(
    data: xr.Dataset | xr.DataArray,
    fill: xr.DataArray,
    spec: PlotSpec,
    ready: PlotReady,
) -> list[Any]:
    """Build holoviews Path elements for isoline overlays; warn on deferred types."""
    import holoviews as hv

    paths: list[Any] = []
    for entry in spec.overlays:
        otype = entry["type"]
        if otype in ("barbs", "extrema", "stream"):
            warnings.warn(
                f"HV overlay type {otype!r} deferred (mpl only)",
                UserWarning,
                stacklevel=2,
            )
            continue
        if otype != "isolines":
            continue
        da = resolve_overlay_field(data, fill, entry.get("var"), spec, ready)
        levels = levels_array(da, entry.get("levels"))
        iso = aether_isolines(da, levels, simplify=entry.get("simplify", 0.0))
        for seg in isoline_segments(iso):
            paths.append(
                hv.Path((seg[:, 0], seg[:, 1])).opts(
                    color=entry.get("color", "black"),
                    line_width=float(entry.get("linewidth", 1.0)),
                )
            )
    return paths
