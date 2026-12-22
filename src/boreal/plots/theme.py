"""Modern matplotlib figure theme for boreal-plots map products."""

from __future__ import annotations

from typing import Any

import cartopy.crs as ccrs
import matplotlib as mpl

_THEME_APPLIED = False

_RC = {
    "font.family": "sans-serif",
    "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial", "sans-serif"],
    "font.size": 9,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.titlepad": 4,
    "axes.labelsize": 9,
    "axes.labelpad": 2,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "figure.dpi": 120,
    "savefig.dpi": 160,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.08,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#333333",
    "axes.linewidth": 0.8,
}


def apply_theme() -> None:
    """Apply boreal-plots rcParams once per process (idempotent)."""
    global _THEME_APPLIED
    if _THEME_APPLIED:
        return
    mpl.rcParams.update(_RC)
    _THEME_APPLIED = True


def new_figure(*, figsize: tuple[float, float], brand: bool = True) -> Any:
    """Create a figure sized by the caller for geo aspect."""
    apply_theme()
    import matplotlib.pyplot as plt

    _ = brand
    return plt.figure(figsize=figsize, layout=None)


def style_map_title(ax: Any, title: str, *, subtitle: str | None = None) -> None:
    """Left-aligned title with optional gray subtitle stacked under it (no overlap).

    Offsets are in *points* (not axes fraction) so wide/short geo panels still
    keep a readable gap between the two lines.
    """
    if subtitle:
        from matplotlib.transforms import ScaledTranslation

        ax.set_title("")  # clear default title slot
        fig = ax.figure
        # Stacked just above the axes: subtitle then title with a tight gap.
        # Offsets in points so short geo panels keep the same rhythm.
        tr_sub = ax.transAxes + ScaledTranslation(0.0, 3.0 / 72.0, fig.dpi_scale_trans)
        tr_title = ax.transAxes + ScaledTranslation(0.0, 18.0 / 72.0, fig.dpi_scale_trans)
        ax.text(
            0.0,
            1.0,
            title,
            transform=tr_title,
            ha="left",
            va="bottom",
            fontsize=16,
            fontweight="bold",
            color="#1a1a1a",
            clip_on=False,
        )
        ax.text(
            0.0,
            1.0,
            subtitle,
            transform=tr_sub,
            ha="left",
            va="bottom",
            fontsize=12,
            color="#555555",
            clip_on=False,
        )
    else:
        ax.set_title(title, loc="left", fontsize=16, fontweight="bold", pad=8)


def add_lonlat_labels(ax: Any, *, gridlines: bool = True) -> None:
    """Longitude / latitude axis labels + optional cartopy gridliners."""
    ax.set_xlabel("Longitude", fontsize=9)
    ax.set_ylabel("Latitude", fontsize=9)
    if not gridlines:
        return
    try:
        gl = ax.gridlines(
            crs=ccrs.PlateCarree(),
            draw_labels=True,
            linewidth=0.35,
            color="#777777",
            alpha=0.4,
            linestyle="-",
            x_inline=False,
            y_inline=False,
        )
        gl.top_labels = False
        gl.right_labels = False
        gl.xlabel_style = {"size": 8}
        gl.ylabel_style = {"size": 8}
    except (AttributeError, TypeError, ValueError):
        ax.grid(True, alpha=0.35)


def finish_figure(fig: Any, *, brand: bool = True, suptitle: str | None = None) -> None:
    """Stamp header chrome: left title + ECCC logo axes (tight-bbox safe)."""
    apply_theme()
    # Leave a slim header for logo / title; maps keep most of the canvas
    fig.subplots_adjust(left=0.05, right=0.99, bottom=0.06, top=0.88, wspace=0.12, hspace=0.30)
    if suptitle:
        fig.text(0.012, 0.965, suptitle, ha="left", va="top", fontsize=14, fontweight="bold", color="#1a1a1a")
    if brand:
        from boreal.plots.branding import add_eccc_lockup

        add_eccc_lockup(fig, x=0.985, y=0.985, width=0.34)
