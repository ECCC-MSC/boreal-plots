"""Matplotlib map backend."""

from __future__ import annotations

import contextlib
from typing import Any

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import numpy as np
import xarray as xr
from matplotlib.figure import Figure
from mpl_toolkits.axes_grid1.inset_locator import inset_axes

from boreal.plots.extents import apply_extent, resolve_extent
from boreal.plots.grid import PlotReady
from boreal.plots.meta import MetaStyle
from boreal.plots.overlays import draw_overlays_mpl
from boreal.plots.spec import PlotSpec
from boreal.plots.theme import add_lonlat_labels, apply_theme, finish_figure, new_figure, style_map_title


def _add_basemap(ax: Any, *, coastlines: bool = True) -> None:
    """Land/ocean/coast — same look as aether.viz.basemap._add_geo_basemap."""
    ax.add_feature(cfeature.OCEAN, facecolor="#d9e6f2", edgecolor="none", zorder=0)
    ax.add_feature(cfeature.LAND, facecolor="#e8e4dc", edgecolor="none", zorder=1)
    if coastlines:
        ax.coastlines(linewidth=0.6, zorder=4)
        ax.add_feature(cfeature.BORDERS, linewidth=0.25, zorder=4)


def _cmap_kwargs(style: MetaStyle) -> dict[str, Any]:
    kw: dict[str, Any] = {}
    if style.cmap is not None and getattr(style.cmap, "mpl", None) is not None:
        kw["cmap"] = style.cmap.mpl
    elif style.mpl_name:
        kw["cmap"] = style.mpl_name
    else:
        kw["cmap"] = "viridis"
    if style.norm is not None:
        kw["norm"] = style.norm
    return kw


def _pcolormesh_panel(
    ax: Any,
    lon: np.ndarray,
    lat: np.ndarray,
    data: np.ndarray,
    *,
    style: MetaStyle,
) -> Any:
    kw = _cmap_kwargs(style)
    return ax.pcolormesh(
        lon,
        lat,
        np.ma.masked_invalid(data),
        transform=ccrs.PlateCarree(),
        shading="nearest",
        zorder=2,
        **kw,
    )


def lonlat_span(lon: np.ndarray, lat: np.ndarray) -> tuple[float, float]:
    """Return (lon_span, lat_span) in degrees."""
    return (
        float(np.nanmax(lon) - np.nanmin(lon)),
        float(np.nanmax(lat) - np.nanmin(lat)),
    )


def geo_panel_figsize(
    lon: np.ndarray,
    lat: np.ndarray,
    *,
    map_width: float = 8.5,
    title_pad: float = 0.85,
    cbar_pad: float = 0.85,
) -> tuple[float, float]:
    """Figure size (inches) so the map plate fills the axes (geo aspect preserved)."""
    lon_span, lat_span = lonlat_span(lon, lat)
    lon_span = max(lon_span, 1.0)
    lat_span = max(lat_span, 1.0)
    map_h = map_width * (lat_span / lon_span)
    return (map_width + cbar_pad, map_h + title_pad)


def compose_figsize(
    lon: np.ndarray,
    lat: np.ndarray,
    *,
    nrows: int,
    ncols: int,
    map_width: float = 9.5,
    header: float = 0.55,
) -> tuple[float, float]:
    """Large multipanel canvas sized to geographic aspect (maps dominate)."""
    lon_span, lat_span = lonlat_span(lon, lat)
    lon_span = max(lon_span, 1.0)
    lat_span = max(lat_span, 1.0)
    map_h = map_width * (lat_span / lon_span)
    # Axes box matches map aspect via set_box_aspect; modest pad for cbar + titles
    cell_w = map_width + 1.15
    cell_h = map_h + 1.15  # room for title + subtitle stack above each map
    return (cell_w * ncols + 0.2, cell_h * nrows + header)


def add_map_colorbar(
    fig: Any,
    ax: Any,
    mappable: Any,
    *,
    label: str | None = None,
    width: str = "2.8%",
) -> Any:
    """Colorbar matching the map plate height (inset; avoids tall GeoAxes letterbox)."""
    cax = inset_axes(
        ax,
        width=width,
        height="100%",
        loc="lower left",
        bbox_to_anchor=(1.02, 0.0, 1.0, 1.0),
        bbox_transform=ax.transAxes,
        borderpad=0,
    )
    cbar = fig.colorbar(mappable, cax=cax)
    if label:
        cbar.set_label(label, fontsize=9)
    cbar.ax.tick_params(labelsize=8)
    return cbar


def _set_extent(
    ax: Any,
    lon: np.ndarray,
    lat: np.ndarray,
    extent: list[float] | str | None,
) -> None:
    """Zoom axes to a geographic bbox (named preset or explicit list).

    Uses :func:`boreal.plots.extents.apply_extent` (aether.viz PlateCarree pattern)
    so the same lon/lat box works for any cartopy projection.
    """
    resolved = resolve_extent(extent)
    if resolved is not None:
        apply_extent(ax, resolved)
        lon_min, lon_max, lat_min, lat_max = resolved
    else:
        lon_min = float(np.nanmin(lon))
        lon_max = float(np.nanmax(lon))
        lat_min = float(np.nanmin(lat))
        lat_max = float(np.nanmax(lat))
        # Pad tiny domains so cartopy does not collapse
        if lon_max - lon_min < 1e-3:
            lon_min, lon_max = lon_min - 1.0, lon_max + 1.0
        if lat_max - lat_min < 1e-3:
            lat_min, lat_max = lat_min - 1.0, lat_max + 1.0
        apply_extent(ax, [lon_min, lon_max, lat_min, lat_max])
    # Lock the axes *box* to geographic aspect so colorbars match the map plate
    # (avoids tall colorbars beside a letterboxed GeoAxes).
    lon_span = max(lon_max - lon_min, 1e-3)
    lat_span = max(lat_max - lat_min, 1e-3)
    with contextlib.suppress(AttributeError, TypeError, ValueError):
        ax.set_box_aspect(lat_span / lon_span)


def _panel_ready(ready: PlotReady, subgrid: str, sl: slice) -> PlotReady:
    y_dim = ready.field.dims[0]
    return PlotReady(
        field=ready.field.isel({y_dim: sl}),
        lon=ready.lon[sl, :],
        lat=ready.lat[sl, :],
        grtyp=ready.grtyp,
        subgrid=subgrid,
        yin_ny=ready.yin_ny,
        mode="geo",
        extras={"panel": subgrid},
    )


def draw_map_axes(
    ax: Any,
    ready: PlotReady,
    style: MetaStyle,
    spec: PlotSpec,
    *,
    data: xr.Dataset | xr.DataArray | None = None,
    fill: xr.DataArray | None = None,
    colorbar: bool | None = None,
) -> Any:
    """Draw fill + overlays onto an existing cartopy axes; return mappable."""
    if ready.mode == "u_dual":
        raise ValueError("draw_map_axes does not support subgrid='both'; use draw_map or yin/yang")
    apply_theme()
    coast = bool(spec.coastlines)
    field = np.asarray(ready.field.values, dtype=float)
    src = data if data is not None else ready.field
    fill_da = fill if fill is not None else ready.field
    plate = ccrs.PlateCarree()
    _set_extent(ax, ready.lon, ready.lat, spec.extent)
    _add_basemap(ax, coastlines=coast)
    pcm = _pcolormesh_panel(ax, ready.lon, ready.lat, field, style=style)
    style_map_title(ax, style.title, subtitle=style.subtitle)
    add_lonlat_labels(ax, gridlines=bool(spec.gridlines))
    if spec.overlays:
        draw_overlays_mpl(ax, src, fill_da, spec, ready, transform=plate)
    show_cbar = bool(spec.colorbar) if colorbar is None else colorbar
    if show_cbar:
        add_map_colorbar(ax.figure, ax, pcm, label=style.units)
    return pcm


def draw_map(
    ready: PlotReady,
    style: MetaStyle,
    spec: PlotSpec,
    *,
    data: xr.Dataset | xr.DataArray | None = None,
    fill: xr.DataArray | None = None,
) -> Figure:
    """Draw a filled map (+ overlays); return the matplotlib Figure."""
    apply_theme()
    coast = bool(spec.coastlines)
    field = np.asarray(ready.field.values, dtype=float)
    src = data if data is not None else ready.field
    fill_da = fill if fill is not None else ready.field
    plate = ccrs.PlateCarree()
    brand = bool(getattr(spec, "brand", True))

    if ready.mode == "u_dual":
        if ready.yin_ny is None:
            raise ValueError("u_dual mode requires yin_ny")
        yin_ny = ready.yin_ny
        # Wide canvas: two geo panels side by side
        fw, fh = geo_panel_figsize(ready.lon[:yin_ny], ready.lat[:yin_ny], map_width=7.0)
        fig = new_figure(figsize=(fw * 2 + 0.4, fh + 0.3), brand=brand)
        ax_yin = fig.add_subplot(1, 2, 1, projection=plate)
        ax_yang = fig.add_subplot(1, 2, 2, projection=plate)
        panels = (
            (ax_yin, "yin", slice(0, yin_ny)),
            (ax_yang, "yang", slice(yin_ny, None)),
        )
        pcm = None
        for ax, label, sl in panels:
            plon = ready.lon[sl, :]
            plat = ready.lat[sl, :]
            pdata = field[sl, :]
            _set_extent(ax, plon, plat, spec.extent)
            _add_basemap(ax, coastlines=coast)
            pcm = _pcolormesh_panel(ax, plon, plat, pdata, style=style)
            style_map_title(ax, label, subtitle=style.subtitle if label == "yin" else None)
            add_lonlat_labels(ax, gridlines=bool(spec.gridlines))
            if spec.overlays:
                draw_overlays_mpl(
                    ax,
                    src,
                    fill_da,
                    spec,
                    _panel_ready(ready, label, sl),
                    transform=plate,
                )
        if spec.colorbar and pcm is not None:
            add_map_colorbar(fig, ax_yang, pcm, label=style.units)
        finish_figure(fig, brand=brand, suptitle=style.title)
        return fig

    fw, fh = geo_panel_figsize(ready.lon, ready.lat, map_width=9.0)
    fig = new_figure(figsize=(fw, fh), brand=brand)
    # Leave room for colorbar on the right via subplot margins
    ax = fig.add_axes([0.07, 0.10, 0.78, 0.78], projection=plate)
    pcm = draw_map_axes(ax, ready, style, spec, data=data, fill=fill_da, colorbar=False)
    finish_figure(fig, brand=brand)
    with contextlib.suppress(Exception):
        x0, x1, y0, y1 = ax.get_extent(plate)
        ax.set_box_aspect((y1 - y0) / max(x1 - x0, 1e-6))
    if bool(spec.colorbar) and pcm is not None:
        add_map_colorbar(fig, ax, pcm, label=style.units)
    return fig


def maybe_savefig(fig: Figure, spec: PlotSpec) -> None:
    """Persist figure when PlotSpec.savefig.path is set."""
    if not spec.savefig:
        return
    path = spec.savefig.get("path")
    if not path:
        return
    kwargs = {k: v for k, v in spec.savefig.items() if k != "path"}
    kwargs.setdefault("dpi", 150)
    kwargs.setdefault("bbox_inches", "tight")
    kwargs.setdefault("pad_inches", 0.08)
    fig.savefig(path, **kwargs)


def savefig_dict(fig: Figure, savefig: dict[str, Any]) -> None:
    """Persist figure from a savefig mapping ``{path, ...}``."""
    path = savefig.get("path")
    if not path:
        return
    kwargs = {k: v for k, v in savefig.items() if k != "path"}
    kwargs.setdefault("dpi", 150)
    kwargs.setdefault("bbox_inches", "tight")
    kwargs.setdefault("pad_inches", 0.08)
    fig.savefig(path, **kwargs)
