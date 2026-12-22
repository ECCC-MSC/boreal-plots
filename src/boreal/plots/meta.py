"""Metadata + colormap resolution from boreal-io-style attrs."""

from __future__ import annotations

import warnings
from dataclasses import dataclass
from typing import Any

import boreal.colormaps as cmc
import numpy as np
import xarray as xr
from matplotlib.colors import Normalize

from boreal.plots.spec import PlotSpec

_FALLBACK_CMAP = "viridis"


@dataclass(frozen=True)
class MetaStyle:
    """Resolved display style for a field."""

    title: str
    units: str | None
    nomvar: str | None
    cmap: Any  # CmcColormap or None
    norm: Any
    mpl_name: str | None
    cmap_name: str | None
    warning: str | None = None
    subtitle: str | None = None


def _attr(obj: Any, *keys: str) -> Any:
    attrs = getattr(obj, "attrs", {}) or {}
    for key in keys:
        if key in attrs and attrs[key] is not None:
            return attrs[key]
    return None


def nomvar_of(da: xr.DataArray) -> str | None:
    """Resolve catalog nomvar: fst_nomvar → nomvar → array name."""
    val = _attr(da, "fst_nomvar", "nomvar")
    if val is not None:
        return str(val)
    if da.name is not None:
        return str(da.name)
    return None


def units_of(da: xr.DataArray) -> str | None:
    val = _attr(da, "units", "unit")
    return str(val) if val is not None else None


def _level_label(da: xr.DataArray) -> str | None:
    for cname in ("level", "pressure", "isobaricInhPa", "vertical", "ip1"):
        if cname in da.coords:
            coord = da.coords[cname]
            if coord.size == 1:
                val = coord.item()
                units = _attr(coord, "units", "unit") or ""
                return f"{val}{(' ' + units) if units else ''}".strip()
    ip1 = _attr(da, "fst_ip1")
    if ip1 is not None:
        return str(ip1)
    return None


def _time_label(da: xr.DataArray) -> str | None:
    for key in ("forecast_period", "forecast_hour", "fst_ip2"):
        val = _attr(da, key)
        if val is not None:
            return str(val)
    for cname in ("time", "lead", "forecast_period"):
        if cname in da.coords:
            coord = da.coords[cname]
            if coord.size == 1:
                return str(coord.item())
    return None


def build_title(da: xr.DataArray, *, override: str | None = None) -> str:
    """Short left-title: long_name / nomvar (units stay in subtitle)."""
    if override is not None:
        return override
    nomvar = nomvar_of(da)
    long_name = _attr(da, "long_name", "standard_name")
    if long_name is not None:
        return str(long_name)
    return nomvar or (str(da.name) if da.name else "field")


def build_subtitle(
    da: xr.DataArray,
    *,
    override: str | None = None,
    units: str | None = None,
) -> str | None:
    """Gray subtitle under the title: units | level | time | etiket."""
    if override is not None:
        return override
    parts: list[str] = []
    u = units if units is not None else units_of(da)
    if u:
        parts.append(str(u))
    level = _level_label(da)
    if level:
        parts.append(level)
    time_lab = _time_label(da)
    if time_lab:
        parts.append(time_lab)
    etiket = _attr(da, "fst_etiket")
    if etiket:
        parts.append(str(etiket))
    return "  ·  ".join(parts) if parts else None


def _lookup_exact(name: str) -> Any:
    """Exact style lookup; raise ValueError if missing."""
    try:
        return cmc[name]
    except (KeyError, AttributeError):
        pass
    try:
        return cmc.get(name)
    except ValueError as exc:
        raise ValueError(f"Unknown colormap {name!r}") from exc


def _pick_from_origin(nomvar: str, origin: str) -> Any | None:
    """Pick a colormap for nomvar restricted to ``origin`` catalog."""
    cat = cmc.origin(origin)
    if not cat:
        return None
    nv = nomvar.upper()
    hits = [c for c in cat.values() if nv in {n.upper() for n in c.nomvars}]
    if hits:
        linear = [c for c in hits if c.kind == "linear"]
        return linear[0] if linear else hits[0]
    # Fall back: global get, accept only if origin matches
    try:
        got = cmc.get(nomvar)
    except ValueError:
        return None
    if getattr(got, "origin", None) == origin:
        return got
    # Same style name present in origin catalog?
    if got.name in cat:
        return cat[got.name]
    return None


def _resolve_cmap(
    nomvar: str | None,
    spec: PlotSpec | None,
) -> tuple[Any | None, str | None, str | None, str | None]:
    """Return (cmap_obj, norm, mpl_name, warning)."""
    warn: str | None = None
    origin = spec.cmap_origin if spec is not None else None
    explicit = spec.cmap if spec is not None else None

    if explicit:
        if origin:
            cat = cmc.origin(origin)
            try:
                cmap_obj = cat[explicit] if explicit in cat else _lookup_exact(explicit)
            except ValueError:
                raise
            if getattr(cmap_obj, "origin", None) and cmap_obj.origin != origin:
                # exact name from full catalog but wrong origin — still allow explicit
                pass
        else:
            cmap_obj = _lookup_exact(explicit)
        return cmap_obj, cmap_obj.norm, cmap_obj.mpl_name, None

    if nomvar is None:
        warn = "No fst_nomvar/nomvar; using fallback colormap 'viridis'"
        return None, None, _FALLBACK_CMAP, warn

    if origin:
        cmap_obj = _pick_from_origin(nomvar, origin)
        if cmap_obj is None:
            warn = f"No colormap for {nomvar!r} with cmap_origin={origin!r}; using 'viridis'"
            return None, None, _FALLBACK_CMAP, warn
        return cmap_obj, cmap_obj.norm, cmap_obj.mpl_name, None

    try:
        cmap_obj = cmc.get(nomvar)
    except ValueError:
        warn = f"Unknown nomvar {nomvar!r}; using fallback colormap 'viridis'"
        return None, None, _FALLBACK_CMAP, warn
    return cmap_obj, cmap_obj.norm, cmap_obj.mpl_name, None


def _apply_limits(norm: Any, spec: PlotSpec | None) -> Any:
    if spec is None:
        return norm
    if spec.vmin is None and spec.vmax is None:
        return norm
    lo = spec.vmin
    hi = spec.vmax
    if lo is None and norm is not None:
        lo = getattr(norm, "vmin", None)
    if hi is None and norm is not None:
        hi = getattr(norm, "vmax", None)
    return Normalize(vmin=lo, vmax=hi)


def _tighten_norm_to_data(norm: Any, da: xr.DataArray, spec: PlotSpec | None) -> Any:
    """If catalog scale dwarfs the field, respan to data (keeps maps from looking solid).

    Skipped when the caller set ``vmin`` / ``vmax``, or for discrete BoundaryNorm
    with levels that already intersect the data.
    """
    if spec is not None and (spec.vmin is not None or spec.vmax is not None):
        return norm
    if norm is None:
        return None
    data = np.asarray(da.values, dtype=float)
    finite = data[np.isfinite(data)]
    if finite.size == 0:
        return norm
    dmin = float(np.min(finite))
    dmax = float(np.max(finite))
    if dmax <= dmin:
        pad = max(1.0, abs(dmin) * 0.05)
        return Normalize(vmin=dmin - pad, vmax=dmax + pad)

    # BoundaryNorm / listed levels: keep when any level sits in the data span
    bounds = getattr(norm, "boundaries", None)
    if bounds is not None:
        b = np.asarray(bounds, dtype=float)
        if np.any((b >= dmin) & (b <= dmax)):
            return norm

    nvmin = getattr(norm, "vmin", None)
    nvmax = getattr(norm, "vmax", None)
    if nvmin is None or nvmax is None:
        pad = 0.02 * (dmax - dmin)
        return Normalize(vmin=dmin - pad, vmax=dmax + pad)
    span = float(nvmax) - float(nvmin)
    dspan = dmax - dmin
    if span <= 0:
        return norm
    # Data uses less than ~20% of the catalog scale → auto-tighten
    if dspan / span < 0.20:
        pad = 0.05 * dspan
        return Normalize(vmin=dmin - pad, vmax=dmax + pad)
    return norm


def resolve(da: xr.DataArray, spec: PlotSpec | None = None) -> MetaStyle:
    """Resolve title, units, and colormap for ``da``.

    When ``spec`` is provided, honor ``title``, ``cmap``, ``cmap_origin``,
    ``vmin`` / ``vmax``.
    """
    if not isinstance(da, xr.DataArray):
        raise TypeError(f"resolve expects xr.DataArray, got {type(da).__name__}")

    nomvar = nomvar_of(da)
    units = units_of(da)
    title = build_title(da, override=spec.title if spec is not None else None)
    subtitle = build_subtitle(
        da,
        override=spec.subtitle if spec is not None else None,
        units=units,
    )

    cmap_obj, norm, mpl_name, warn = _resolve_cmap(nomvar, spec)
    norm = _apply_limits(norm, spec)
    norm = _tighten_norm_to_data(norm, da, spec)

    if warn:
        warnings.warn(warn, UserWarning, stacklevel=2)

    cmap_name = None
    if cmap_obj is not None:
        cmap_name = getattr(cmap_obj, "name", None)
    elif mpl_name is not None:
        cmap_name = mpl_name

    return MetaStyle(
        title=title,
        units=units,
        nomvar=nomvar,
        cmap=cmap_obj,
        norm=norm,
        mpl_name=mpl_name,
        cmap_name=cmap_name,
        warning=warn,
        subtitle=subtitle,
    )
