"""DIY skew-T–log-p and hodograph (no MetPy); kind names tephigram / hodograph."""

from __future__ import annotations

import warnings
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import xarray as xr
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure

from boreal.plots import thermo
from boreal.plots.meta import resolve
from boreal.plots.spec import PlotSpec

_SKEW = 37.5  # °C per log10 decade of p (US-style skew-T)
_P_REF = 1000.0


def sample_profile(
    ds: xr.Dataset | xr.DataArray,
    point: dict[str, Any],
) -> xr.Dataset | xr.DataArray:
    """Nearest horizontal index by squared lat/lon distance (not geodesic).

    ``point`` must contain ``lon`` and ``lat`` (degrees).
    """
    if "lon" not in point or "lat" not in point:
        raise ValueError("point requires lon and lat")
    lon0 = float(point["lon"])
    lat0 = float(point["lat"])

    def _nearest(obj: xr.Dataset | xr.DataArray) -> xr.Dataset | xr.DataArray:
        lon_c = None
        lat_c = None
        for name in ("lon", "longitude"):
            if name in obj.coords or (isinstance(obj, xr.Dataset) and name in obj):
                lon_c = obj.coords[name] if name in obj.coords else obj[name]
                break
        for name in ("lat", "latitude"):
            if name in obj.coords or (isinstance(obj, xr.Dataset) and name in obj):
                lat_c = obj.coords[name] if name in obj.coords else obj[name]
                break
        if lon_c is None or lat_c is None:
            raise ValueError("sample_profile needs lon/lat coordinates")
        lon = np.asarray(lon_c)
        lat = np.asarray(lat_c)
        if lon.ndim == 1 and lat.ndim == 1 and set(lon_c.dims) != set(lat_c.dims):
            # 1-D orthogonal: pick nearest along each axis
            i_lat = int(np.argmin((lat - lat0) ** 2))
            i_lon = int(np.argmin((lon - lon0) ** 2))
            return obj.isel({lat_c.dims[0]: i_lat, lon_c.dims[0]: i_lon})
        # 2-D (or broadcastable) horizontal
        if lon.ndim == 1 and lat.ndim == 1:
            lon2, lat2 = np.meshgrid(lon, lat)
            y_dim, x_dim = lat_c.dims[0], lon_c.dims[0]
        else:
            lon2, lat2 = lon, lat
            # find two horizontal dims
            dims = list(lon_c.dims)
            if len(dims) != 2:
                raise ValueError(f"Expected 2-D lon/lat, got dims={dims}")
            y_dim, x_dim = dims[0], dims[1]
        dist2 = (lat2 - lat0) ** 2 + (lon2 - lon0) ** 2
        flat = int(np.nanargmin(dist2))
        ji = np.unravel_index(flat, dist2.shape)
        return obj.isel({y_dim: int(ji[0]), x_dim: int(ji[1])})

    return _nearest(ds)


def _pressure_hpa(da: xr.DataArray | xr.Dataset) -> np.ndarray:
    for name in ("pressure", "pres", "level", "plev", "p"):
        if isinstance(da, xr.Dataset):
            if name in da.coords:
                return np.asarray(da.coords[name], dtype=float)
            if name in da:
                return np.asarray(da[name], dtype=float)
        else:
            if name in da.coords:
                return np.asarray(da.coords[name], dtype=float)
    # try first 1-D non-horizontal coord
    if isinstance(da, xr.DataArray):
        for dim in da.dims:
            if dim not in ("lat", "lon", "y", "x", "longitude", "latitude"):
                return np.asarray(da.coords[dim], dtype=float)
    raise ValueError("Could not find pressure/level coordinate for sounding")


def _get_var(ds: xr.Dataset, *names: str) -> xr.DataArray | None:
    for name in names:
        if name in ds:
            return ds[name]
        for n, da in ds.data_vars.items():
            if str(da.attrs.get("fst_nomvar", "")) == name or n == name:
                return da
    return None


def _skew_x(t_c: np.ndarray, p_hpa: np.ndarray) -> np.ndarray:
    return np.asarray(t_c, dtype=float) + _SKEW * np.log10(_P_REF / np.asarray(p_hpa, dtype=float))


def _y_logp(p_hpa: np.ndarray) -> np.ndarray:
    return -np.log(np.asarray(p_hpa, dtype=float))


def _draw_skewt_background(ax: Any, p_bottom: float, p_top: float) -> None:
    p = np.logspace(np.log10(p_bottom), np.log10(p_top), 80)
    y = _y_logp(p)
    # isotherms
    for t in range(-80, 51, 10):
        x = _skew_x(np.full_like(p, float(t)), p)
        ax.plot(x, y, color="0.75", lw=0.5, zorder=0)
    # dry adiabats
    for th in range(240, 401, 20):
        t = thermo.t_from_theta(float(th), p)
        ax.plot(_skew_x(t, p), y, color="0.8", lw=0.5, ls="--", zorder=0)
    # mixing-ratio lines (g/kg)
    for w in (0.4, 1.0, 2.0, 4.0, 8.0, 12.0, 16.0, 20.0):
        t = thermo.t_from_mixing_ratio(w, p)
        ax.plot(_skew_x(t, p), y, color="#7a9e7a", lw=0.4, ls=":", zorder=0)
    # moist adiabats (light)
    for t0 in (0.0, 10.0, 20.0, 30.0):
        t = thermo.moist_adiabat_t(t0, p_bottom, p)
        ax.plot(_skew_x(t, p), y, color="0.85", lw=0.5, zorder=0)
    # pressure ticks
    p_ticks = np.array([1000, 850, 700, 500, 400, 300, 250, 200, 150, 100], dtype=float)
    p_ticks = p_ticks[(p_ticks <= p_bottom) & (p_ticks >= p_top)]
    ax.set_yticks(_y_logp(p_ticks))
    ax.set_yticklabels([f"{int(v)}" for v in p_ticks])
    ax.set_ylabel("Pressure (hPa)")
    ax.set_xlabel("Temperature (°C, skewed)")


def plot_tephigram(data: xr.Dataset | xr.DataArray, spec: PlotSpec) -> Figure:
    """Draw a lightweight skew-T–log-p (API kind ``tephigram``)."""
    if spec.backend != "mpl":
        raise ValueError("kind='tephigram' requires backend='mpl'")
    if isinstance(data, xr.DataArray):
        ds = data.to_dataset(name=data.name or "TT")
    else:
        ds = data
    if spec.point is not None:
        sampled = sample_profile(ds, spec.point)
        if isinstance(sampled, xr.DataArray):
            ds = sampled.to_dataset(name=sampled.name or "TT")
        else:
            ds = sampled

    tt = _get_var(ds, "TT", "t", "temp", "temperature")
    if tt is None:
        # single var fallback
        names = list(ds.data_vars)
        if not names:
            raise ValueError("tephigram needs TT (or temperature)")
        tt = ds[names[0]]
    td = _get_var(ds, "TD", "td", "dewpoint")

    p = _pressure_hpa(tt if tt.ndim else ds)
    t_vals = np.asarray(tt.values, dtype=float).ravel()
    if p.size != t_vals.size:
        # align along shared pressure dim
        p = _pressure_hpa(ds)
        t_vals = np.asarray(tt.values, dtype=float).ravel()
    if p.size != t_vals.size:
        raise ValueError(f"Pressure size {p.size} != TT size {t_vals.size}")

    p_bottom = float(spec.p_bottom if spec.p_bottom is not None else np.nanmax(p))
    p_top = float(spec.p_top if spec.p_top is not None else max(np.nanmin(p), 100.0))
    mask = (p <= p_bottom) & (p >= p_top) & np.isfinite(t_vals) & np.isfinite(p)
    p_m, t_m = p[mask], t_vals[mask]
    order = np.argsort(p_m)[::-1]
    p_m, t_m = p_m[order], t_m[order]

    style = resolve(tt, spec)
    fig, ax = plt.subplots(figsize=(7, 8), layout="constrained")
    _draw_skewt_background(ax, p_bottom, p_top)
    ax.plot(_skew_x(t_m, p_m), _y_logp(p_m), color="r", lw=1.8, label="TT", zorder=3)
    if td is not None:
        td_vals = np.asarray(td.values, dtype=float).ravel()[mask][order]
        ax.plot(_skew_x(td_vals, p_m), _y_logp(p_m), color="g", lw=1.5, label="TD", zorder=3)
    if spec.show_parcel:
        warnings.warn(
            "show_parcel is a stub in M5 (no full parcel/CAPE productization)",
            UserWarning,
            stacklevel=2,
        )
    ax.set_xlim(_skew_x(-40.0, 1000.0), _skew_x(40.0, 1000.0))
    ax.set_ylim(_y_logp(p_bottom), _y_logp(p_top))
    ax.set_title(style.title or "Skew-T (tephigram kind)")
    ax.legend(loc="upper right", fontsize=8)
    from boreal.plots.backends.mpl import maybe_savefig

    maybe_savefig(fig, spec)
    return fig


def _uv_to_display(
    u: np.ndarray,
    v: np.ndarray,
    unit: str | None,
) -> tuple[np.ndarray, np.ndarray, str]:
    """Return u,v in display units and label."""
    u = np.asarray(u, dtype=float)
    v = np.asarray(v, dtype=float)
    want = (unit or "knots").lower().replace("/", "_").replace("-", "_")
    if want in ("m_s", "ms", "m_s_1", "mps"):
        return u, v, "m/s"
    # assume input m/s → knots
    return u * 1.94384, v * 1.94384, "knots"


def plot_hodograph(data: xr.Dataset | xr.DataArray, spec: PlotSpec) -> Figure:
    """UV hodograph with optional speed rings and color-by-height."""
    if spec.backend != "mpl":
        raise ValueError("kind='hodograph' requires backend='mpl'")
    if isinstance(data, xr.DataArray):
        raise ValueError("hodograph requires a Dataset with UU/VV")
    ds = data
    if spec.point is not None:
        sampled = sample_profile(ds, spec.point)
        assert isinstance(sampled, xr.Dataset)
        ds = sampled
    uu = _get_var(ds, "UU", "u", "u_wind")
    vv = _get_var(ds, "VV", "v", "v_wind")
    if uu is None or vv is None:
        raise ValueError("hodograph needs UU and VV")
    u = np.asarray(uu.values, dtype=float).ravel()
    v = np.asarray(vv.values, dtype=float).ravel()
    try:
        p = _pressure_hpa(uu)
    except ValueError:
        p = np.arange(u.size, dtype=float)
    mask = np.isfinite(u) & np.isfinite(v)
    u, v, p = u[mask], v[mask], p[mask] if p.size == mask.size else p[: mask.sum()]
    order = np.argsort(p)[::-1]
    u, v, p = u[order], v[order], p[order]
    u_d, v_d, unit_label = _uv_to_display(u, v, spec.unit)

    rings = spec.rings if spec.rings is not None else [10.0, 20.0, 30.0, 40.0]
    fig, ax = plt.subplots(figsize=(6, 6), layout="constrained")
    ax.set_aspect("equal")
    for r in rings:
        circ = plt.Circle((0, 0), r, fill=False, color="0.7", lw=0.6, zorder=0)
        ax.add_patch(circ)
        ax.text(0, r, f"{int(r)}", ha="center", va="bottom", fontsize=7, color="0.5")
    ax.axhline(0, color="0.5", lw=0.4)
    ax.axvline(0, color="0.5", lw=0.4)

    if spec.colors_by_height and p.size > 1:
        pts = np.column_stack([u_d, v_d]).reshape(-1, 1, 2)
        segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
        lc = LineCollection(segs, cmap="viridis", norm=plt.Normalize(p.min(), p.max()), zorder=2)
        lc.set_array(0.5 * (p[:-1] + p[1:]))
        lc.set_linewidth(2.0)
        ax.add_collection(lc)
        cbar = fig.colorbar(lc, ax=ax, fraction=0.046, pad=0.04)
        cbar.set_label("Pressure (hPa)")
    else:
        ax.plot(u_d, v_d, color="k", lw=1.5, zorder=2)
        ax.plot(u_d[0], v_d[0], "go", ms=6, zorder=3)
        ax.plot(u_d[-1], v_d[-1], "ro", ms=6, zorder=3)

    lim = max(float(np.nanmax(np.hypot(u_d, v_d))), max(rings) if rings else 40.0) * 1.1
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_xlabel(f"U ({unit_label})")
    ax.set_ylabel(f"V ({unit_label})")
    title = spec.title or "Hodograph"
    ax.set_title(title)
    from boreal.plots.backends.mpl import maybe_savefig

    maybe_savefig(fig, spec)
    return fig


def plot_sounding_pair(data: xr.Dataset, spec: PlotSpec) -> Figure:
    """One Figure: skew-T | hodograph for acceptance / artifacts."""
    if isinstance(data, xr.DataArray):
        raise TypeError("plot_sounding_pair needs Dataset")
    ds = data
    if spec.point is not None:
        sampled = sample_profile(ds, spec.point)
        assert isinstance(sampled, xr.Dataset)
        ds = sampled

    fig = plt.figure(figsize=(12, 7), layout="constrained")
    ax0 = fig.add_subplot(1, 2, 1)
    ax1 = fig.add_subplot(1, 2, 2)

    tt = _get_var(ds, "TT", "t", "temp", "temperature")
    if tt is None:
        raise ValueError("sounding pair needs TT")
    td = _get_var(ds, "TD", "td", "dewpoint")
    p = _pressure_hpa(tt)
    t_vals = np.asarray(tt.values, dtype=float).ravel()
    p_bottom = float(spec.p_bottom if spec.p_bottom is not None else np.nanmax(p))
    p_top = float(spec.p_top if spec.p_top is not None else max(np.nanmin(p), 100.0))
    mask = (p <= p_bottom) & (p >= p_top) & np.isfinite(t_vals)
    p_m, t_m = p[mask], t_vals[mask]
    order = np.argsort(p_m)[::-1]
    p_m, t_m = p_m[order], t_m[order]
    _draw_skewt_background(ax0, p_bottom, p_top)
    ax0.plot(_skew_x(t_m, p_m), _y_logp(p_m), "r", lw=1.8, label="TT")
    if td is not None:
        td_vals = np.asarray(td.values, dtype=float).ravel()[mask][order]
        ax0.plot(_skew_x(td_vals, p_m), _y_logp(p_m), "g", lw=1.5, label="TD")
    ax0.set_xlim(_skew_x(-40.0, 1000.0), _skew_x(40.0, 1000.0))
    ax0.set_ylim(_y_logp(p_bottom), _y_logp(p_top))
    ax0.set_title(spec.title or "Skew-T")
    ax0.legend(loc="upper right", fontsize=8)

    uu = _get_var(ds, "UU", "u")
    vv = _get_var(ds, "VV", "v")
    if uu is None or vv is None:
        raise ValueError("sounding pair needs UU/VV")
    u = np.asarray(uu.values, dtype=float).ravel()[mask][order]
    v = np.asarray(vv.values, dtype=float).ravel()[mask][order]
    u_d, v_d, unit_label = _uv_to_display(u, v, spec.unit)
    rings = spec.rings if spec.rings is not None else [10.0, 20.0, 30.0, 40.0]
    ax1.set_aspect("equal")
    for r in rings:
        ax1.add_patch(plt.Circle((0, 0), r, fill=False, color="0.7", lw=0.6))
    ax1.axhline(0, color="0.5", lw=0.4)
    ax1.axvline(0, color="0.5", lw=0.4)
    if spec.colors_by_height:
        pts = np.column_stack([u_d, v_d]).reshape(-1, 1, 2)
        segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
        lc = LineCollection(segs, cmap="viridis", zorder=2)
        lc.set_array(0.5 * (p_m[:-1] + p_m[1:]))
        lc.set_linewidth(2.0)
        ax1.add_collection(lc)
    else:
        ax1.plot(u_d, v_d, "k-", lw=1.5)
    lim = max(float(np.nanmax(np.hypot(u_d, v_d))), max(rings)) * 1.1
    ax1.set_xlim(-lim, lim)
    ax1.set_ylim(-lim, lim)
    ax1.set_xlabel(f"U ({unit_label})")
    ax1.set_ylabel(f"V ({unit_label})")
    ax1.set_title("Hodograph")

    from boreal.plots.backends.mpl import maybe_savefig

    maybe_savefig(fig, spec)
    return fig
