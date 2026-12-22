"""Multipanel compose from PlotSpec lists / compose YAML (mpl)."""

from __future__ import annotations

import contextlib
import re
import string
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import cartopy.crs as ccrs
import xarray as xr
from matplotlib.figure import Figure

from boreal.plots.backends import mpl as mpl_backend
from boreal.plots.grid import prepare
from boreal.plots.meta import MetaStyle, resolve
from boreal.plots.plots.maps import select_field
from boreal.plots.spec import ComposeDocument, PlotSpec, load_compose, normalize
from boreal.plots.theme import apply_theme, finish_figure, new_figure

_LAYOUT_RX = re.compile(r"^(\d+)\s*[xX]\s*(\d+)$")


def parse_layout(layout: str | Sequence[int], *, n_panels: int | None = None) -> tuple[int, int]:
    """Parse layout into ``(nrows, ncols)``.

    Accepts ``\"2x2\"``, ``[r, c]``, or ``\"stack\"`` (needs ``n_panels``).
    """
    if isinstance(layout, str):
        key = layout.strip().lower()
        if key == "stack":
            if n_panels is None or n_panels < 1:
                raise ValueError("layout='stack' requires n_panels >= 1")
            return n_panels, 1
        m = _LAYOUT_RX.match(key)
        if not m:
            raise ValueError(f"Invalid layout {layout!r}; expected 'RxC', [r,c], or 'stack'")
        nrows, ncols = int(m.group(1)), int(m.group(2))
        if nrows < 1 or ncols < 1:
            raise ValueError(f"layout dimensions must be positive, got {nrows}x{ncols}")
        return nrows, ncols
    if isinstance(layout, Sequence) and len(layout) == 2:
        nrows, ncols = int(layout[0]), int(layout[1])
        if nrows < 1 or ncols < 1:
            raise ValueError(f"layout dimensions must be positive, got {nrows}x{ncols}")
        return nrows, ncols
    raise ValueError(f"Invalid layout {layout!r}; expected 'RxC', [r,c], or 'stack'")


def _coerce_document(
    panels: ComposeDocument | Sequence[Any] | str | Path,
    *,
    layout: str | list[int] | None,
    backend: str,
    share_colorbar: bool | None,
    panel_labels: bool | None,
    brand: bool | None,
    suptitle: str | None,
    savefig: dict[str, Any] | None,
    sharex: bool | None,
    sharey: bool | None,
) -> ComposeDocument:
    if isinstance(panels, ComposeDocument):
        doc = panels
    elif isinstance(panels, (str, Path)):
        doc = load_compose(panels)
    elif isinstance(panels, Sequence):
        normed: list[PlotSpec | None] = []
        for p in panels:
            if p is None:
                normed.append(None)
            elif isinstance(p, PlotSpec):
                normed.append(p)
            elif isinstance(p, dict):
                normed.append(normalize(p))
            else:
                raise TypeError(f"panel must be PlotSpec, dict, or None, got {type(p).__name__}")
        doc = ComposeDocument(panels=normed, layout=layout or "1x1", backend=backend)
    else:
        raise TypeError(f"panels must be ComposeDocument, sequence, or path, got {type(panels).__name__}")

    # Kwargs override document fields when provided
    return ComposeDocument(
        version=doc.version,
        layout=layout if layout is not None else doc.layout,
        backend=backend if backend else doc.backend,
        panels=list(doc.panels),
        suptitle=suptitle if suptitle is not None else doc.suptitle,
        share_colorbar=doc.share_colorbar if share_colorbar is None else share_colorbar,
        panel_labels=doc.panel_labels if panel_labels is None else panel_labels,
        brand=doc.brand if brand is None else brand,
        sharex=doc.sharex if sharex is None else sharex,
        sharey=doc.sharey if sharey is None else sharey,
        savefig=savefig if savefig is not None else doc.savefig,
    )


def _bind_panel_data(
    data: xr.Dataset | xr.DataArray | Mapping[Any, xr.Dataset | xr.DataArray],
    panel: PlotSpec,
    index: int,
) -> xr.Dataset | xr.DataArray:
    # xr.Dataset is a Mapping — only treat plain dict-like panel maps separately
    if isinstance(data, dict):
        if index in data:
            return data[index]
        if panel.var is not None and panel.var in data:
            return data[panel.var]
        raise KeyError(f"No data for panel {index} (var={panel.var!r}); keys={list(data)}")
    if isinstance(data, (xr.Dataset, xr.DataArray)):
        return data
    if isinstance(data, Mapping):
        if index in data:
            return data[index]
        if panel.var is not None and panel.var in data:
            return data[panel.var]
        raise KeyError(f"No data for panel {index} (var={panel.var!r}); keys={list(data)}")
    raise TypeError(f"Unsupported compose data type {type(data).__name__}")


def _cmap_identity(style: MetaStyle) -> tuple[Any, Any]:
    return (style.units, style.cmap_name or style.mpl_name)


def _panel_label(i: int) -> str:
    # a..z then aa..
    letters = string.ascii_lowercase
    if i < 26:
        return f"({letters[i]})"
    return f"({letters[i // 26 - 1]}{letters[i % 26]})"


def compose(
    data: xr.Dataset | xr.DataArray | Mapping[Any, xr.Dataset | xr.DataArray],
    panels: ComposeDocument | Sequence[Any] | str | Path,
    *,
    layout: str | list[int] | None = None,
    backend: str = "mpl",
    share_colorbar: bool | None = None,
    panel_labels: bool | None = None,
    brand: bool | None = None,
    suptitle: str | None = None,
    savefig: dict[str, Any] | None = None,
    sharex: bool | None = None,
    sharey: bool | None = None,
) -> Figure:
    """Build a multipanel matplotlib Figure from PlotSpecs.

    ``backend=\"hv\"`` is not implemented in M6.
    """
    doc = _coerce_document(
        panels,
        layout=layout,
        backend=backend,
        share_colorbar=share_colorbar,
        panel_labels=panel_labels,
        brand=brand,
        suptitle=suptitle,
        savefig=savefig,
        sharex=sharex,
        sharey=sharey,
    )
    if doc.backend != "mpl":
        raise ValueError("compose supports backend='mpl' only in M6 (HV deferred)")

    apply_theme()
    n = len(doc.panels)
    if n == 0:
        raise ValueError("compose requires at least one panel slot")
    nrows, ncols = parse_layout(doc.layout, n_panels=n)
    if n != nrows * ncols:
        raise ValueError(f"panel count {n} does not match layout {nrows}x{ncols} ({nrows * ncols} slots)")

    # Pre-resolve first real panel to size the canvas to geographic aspect
    ref_ready = None
    for idx, panel in enumerate(doc.panels):
        if panel is None:
            continue
        if panel.kind != "map":
            raise ValueError(f"compose panel {idx}: only kind='map' supported in M6, got {panel.kind!r}")
        if panel.subgrid == "both":
            raise ValueError(f"compose panel {idx}: subgrid='both' not supported; use yin or yang")
        panel_data = _bind_panel_data(data, panel, idx)
        da = select_field(panel_data, panel)
        ref_ready = prepare(da, subgrid=panel.subgrid, projection=panel.projection)
        break
    if ref_ready is None:
        raise ValueError("compose requires at least one non-null map panel")

    figsize = mpl_backend.compose_figsize(ref_ready.lon, ref_ready.lat, nrows=nrows, ncols=ncols, map_width=9.5)
    fig = new_figure(figsize=figsize, brand=doc.brand)
    plate = ccrs.PlateCarree()
    drawn_axes: list[Any] = []
    pcms: list[Any] = []
    styles: list[MetaStyle] = []
    drawn_panels: list[PlotSpec] = []
    label_i = 0

    for idx, panel in enumerate(doc.panels):
        if panel is None:
            continue
        if panel.kind != "map":
            raise ValueError(f"compose panel {idx}: only kind='map' supported in M6, got {panel.kind!r}")
        if panel.subgrid == "both":
            raise ValueError(f"compose panel {idx}: subgrid='both' not supported; use yin or yang")

        panel_data = _bind_panel_data(data, panel, idx)
        da = select_field(panel_data, panel)
        style = resolve(da, panel)
        ready = prepare(da, subgrid=panel.subgrid, projection=panel.projection)

        ax = fig.add_subplot(nrows, ncols, idx + 1, projection=plate)
        # sharex/sharey limited for cartopy; set only when requested and prior ax exists
        if doc.sharex and drawn_axes:
            ax.sharex(drawn_axes[0])
        if doc.sharey and drawn_axes:
            ax.sharey(drawn_axes[0])

        # Colorbar after layout — inset height must match final geo box aspect
        pcm = mpl_backend.draw_map_axes(
            ax,
            ready,
            style,
            panel,
            data=panel_data,
            fill=da,
            colorbar=False,
        )
        drawn_axes.append(ax)
        pcms.append(pcm)
        styles.append(style)
        drawn_panels.append(panel)

        if doc.panel_labels:
            ax.text(
                0.02,
                0.98,
                _panel_label(label_i),
                transform=ax.transAxes,
                va="top",
                ha="left",
                fontsize=11,
                fontweight="bold",
                zorder=10,
                bbox={"facecolor": "white", "alpha": 0.7, "edgecolor": "none", "pad": 1.5},
            )
            label_i += 1

    finish_figure(fig, brand=doc.brand, suptitle=doc.suptitle)

    # Lock each map box to geographic aspect, then attach matching colorbars
    for ax in drawn_axes:
        with contextlib.suppress(Exception):
            x0, x1, y0, y1 = ax.get_extent(ccrs.PlateCarree())
            ax.set_box_aspect((y1 - y0) / max(x1 - x0, 1e-6))

    if doc.share_colorbar and pcms:
        ids = {_cmap_identity(s) for s in styles}
        if len(ids) == 1:
            mpl_backend.add_map_colorbar(fig, drawn_axes[-1], pcms[0], label=styles[0].units)
        else:
            for ax, pcm, style in zip(drawn_axes, pcms, styles, strict=True):
                mpl_backend.add_map_colorbar(fig, ax, pcm, label=style.units)
    else:
        for ax, pcm, style, panel in zip(drawn_axes, pcms, styles, drawn_panels, strict=True):
            if bool(panel.colorbar):
                mpl_backend.add_map_colorbar(fig, ax, pcm, label=style.units)
    if doc.savefig:
        mpl_backend.savefig_dict(fig, doc.savefig)
    return fig
