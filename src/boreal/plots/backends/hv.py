"""HoloViz / GeoViews map backend."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import cartopy.crs as ccrs
import geoviews as gv
import holoviews as hv
import numpy as np
import xarray as xr
from boreal.colormaps.hv import register_holoviews

from boreal.plots.extents import resolve_extent
from boreal.plots.grid import PlotReady
from boreal.plots.meta import MetaStyle
from boreal.plots.overlays import hv_isoline_paths
from boreal.plots.spec import PlotSpec

_HV_READY = False
_PLATE = ccrs.PlateCarree()


def _ensure_hv() -> None:
    global _HV_READY
    if _HV_READY:
        return
    hv.extension("bokeh")
    register_holoviews()
    _HV_READY = True


def _cmap_name(style: MetaStyle) -> str:
    if style.mpl_name:
        return style.mpl_name
    return "viridis"


def _clim(style: MetaStyle) -> tuple[float, float] | None:
    norm = style.norm
    if norm is None:
        return None
    lo = getattr(norm, "vmin", None)
    hi = getattr(norm, "vmax", None)
    if lo is None or hi is None:
        return None
    return float(lo), float(hi)


def _quadmesh(
    lon: np.ndarray,
    lat: np.ndarray,
    data: np.ndarray,
    *,
    style: MetaStyle,
    spec: PlotSpec,
    title: str | None = None,
) -> Any:
    values = np.ma.filled(np.ma.masked_invalid(data), np.nan)
    qm = gv.QuadMesh((lon, lat, values), ["lon", "lat"], vdims=["z"], crs=_PLATE)
    opts: dict[str, Any] = {
        "cmap": _cmap_name(style),
        "colorbar": bool(spec.colorbar),
        "tools": ["hover"],
        "line_alpha": 0,
        "projection": _PLATE,
    }
    clim = _clim(style)
    if clim is not None:
        opts["clim"] = clim
    if title is not None:
        opts["title"] = title
    elif style.title:
        opts["title"] = style.title
    return qm.opts(**opts)


def _with_coast(layer: Any, *, coastlines: bool) -> Any:
    if not coastlines:
        return layer
    features = gv.feature.coastline * gv.feature.borders
    return layer * features


def _with_extent(layer: Any, extent: list[float] | str | None) -> Any:
    """Clip HV map to a geographic lon/lat bbox (named or explicit)."""
    resolved = resolve_extent(extent)
    if resolved is None:
        return layer
    lon0, lon1, lat0, lat1 = resolved
    return layer.opts(xlim=(lon0, lon1), ylim=(lat0, lat1))


def _overlay_layer(
    base: Any,
    *,
    data: xr.Dataset | xr.DataArray,
    fill: xr.DataArray,
    spec: PlotSpec,
    ready: PlotReady,
) -> Any:
    if not spec.overlays:
        return base
    paths = hv_isoline_paths(data, fill, spec, ready)
    out = base
    for path in paths:
        out = out * path
    return out


def draw_map(
    ready: PlotReady,
    style: MetaStyle,
    spec: PlotSpec,
    *,
    data: xr.Dataset | xr.DataArray | None = None,
    fill: xr.DataArray | None = None,
) -> Any:
    """Build a HoloViews/GeoViews map from prepared field + MetaStyle."""
    _ensure_hv()
    field = np.asarray(ready.field.values, dtype=float)
    coast = bool(spec.coastlines)
    src = data if data is not None else ready.field
    fill_da = fill if fill is not None else ready.field

    if ready.mode == "u_dual":
        if ready.yin_ny is None:
            raise ValueError("u_dual mode requires yin_ny")
        yin_ny = ready.yin_ny
        y_dim = ready.field.dims[0]
        yin_ready = PlotReady(
            field=ready.field.isel({y_dim: slice(0, yin_ny)}),
            lon=ready.lon[:yin_ny],
            lat=ready.lat[:yin_ny],
            grtyp=ready.grtyp,
            subgrid="yin",
            yin_ny=yin_ny,
            mode="geo",
        )
        yang_ready = PlotReady(
            field=ready.field.isel({y_dim: slice(yin_ny, None)}),
            lon=ready.lon[yin_ny:],
            lat=ready.lat[yin_ny:],
            grtyp=ready.grtyp,
            subgrid="yang",
            yin_ny=yin_ny,
            mode="geo",
        )
        yin = _with_coast(
            _overlay_layer(
                _quadmesh(
                    ready.lon[:yin_ny],
                    ready.lat[:yin_ny],
                    field[:yin_ny],
                    style=style,
                    spec=spec,
                    title="yin",
                ),
                data=src,
                fill=fill_da,
                spec=spec,
                ready=yin_ready,
            ),
            coastlines=coast,
        )
        yang = _with_coast(
            _overlay_layer(
                _quadmesh(
                    ready.lon[yin_ny:],
                    ready.lat[yin_ny:],
                    field[yin_ny:],
                    style=style,
                    spec=spec,
                    title="yang",
                ),
                data=src,
                fill=fill_da,
                spec=spec,
                ready=yang_ready,
            ),
            coastlines=coast,
        )
        layout = (yin + yang).cols(2)
        if style.title:
            layout = layout.opts(title=style.title)
        return _with_extent(layout, spec.extent)

    qm = _quadmesh(ready.lon, ready.lat, field, style=style, spec=spec)
    layered = _overlay_layer(qm, data=src, fill=fill_da, spec=spec, ready=ready)
    return _with_extent(_with_coast(layered, coastlines=coast), spec.extent)


def maybe_save_hv(obj: Any, spec: PlotSpec) -> None:
    """Best-effort static export when PlotSpec.savefig.path is set."""
    if not spec.savefig:
        return
    path = spec.savefig.get("path")
    if not path:
        return
    p = Path(path)
    fmt = p.suffix.lstrip(".").lower() or "png"
    if fmt not in {"png", "html", "svg"}:
        fmt = "png"
    try:
        hv.save(obj, filename=str(p.with_suffix("")), fmt=fmt)
    except (OSError, RuntimeError, ValueError, ImportError, KeyError) as exc:
        print(f"hv.save skipped ({exc})")
