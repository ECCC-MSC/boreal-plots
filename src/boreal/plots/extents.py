"""Named geographic extents and projection-safe bbox application.

Presets are lon/lat boxes in cartopy ``set_extent`` order
``[lon0, lon1, lat0, lat1]`` (west, east, south, north).

Application follows **aether.viz** convention: always pass the bbox in
``PlateCarree`` so cartopy remaps into ``ax.projection`` (PlateCarree,
Lambert, polar stereo, …). Edge sampling mirrors
``aether.Grid.intersects_lonlat_bbox`` when computing projected limits.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from typing import Any

import numpy as np

# Cartopy order: [lon_west, lon_east, lat_south, lat_north]
EXTENTS: dict[str, list[float]] = {
    "global": [-180.0, 180.0, -90.0, 90.0],
    "north_america": [-170.0, -50.0, 15.0, 75.0],
    "canada": [-141.0, -52.0, 41.0, 84.0],
    "quebec": [-80.0, -57.0, 44.5, 63.0],
    "ontario": [-95.0, -74.0, 41.5, 57.0],
    "british_columbia": [-139.0, -114.0, 48.0, 60.0],
    "prairies": [-120.0, -95.0, 48.5, 60.0],
    "atlantic": [-68.0, -52.0, 43.0, 52.0],
    "east": [-80.0, -50.0, 42.0, 63.0],
    "west": [-141.0, -100.0, 48.0, 70.0],
    "arctic": [-141.0, -50.0, 60.0, 84.0],
    "us_contiguous": [-125.0, -66.0, 24.0, 50.0],
}

_ALIASES: dict[str, str] = {
    "globe": "global",
    "world": "global",
    "na": "north_america",
    "northamerica": "north_america",
    "north_american": "north_america",
    "ca": "canada",
    "can": "canada",
    "qc": "quebec",
    "que": "quebec",
    "on": "ontario",
    "bc": "british_columbia",
    "britishcolumbia": "british_columbia",
    "prairie": "prairies",
    "maritimes": "atlantic",
    "canada_east": "east",
    "eastern_canada": "east",
    "canada_west": "west",
    "western_canada": "west",
    "conus": "us_contiguous",
    "usa": "us_contiguous",
    "us": "us_contiguous",
}


def _slug(name: str) -> str:
    """Normalize a display name to a catalog key (accents/spaces → snake)."""
    text = unicodedata.normalize("NFKD", str(name).strip())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.lower().replace("-", "_").replace(" ", "_")
    text = re.sub(r"[^a-z0-9_]+", "", text)
    text = re.sub(r"_+", "_", text).strip("_")
    return text


def list_extents() -> list[str]:
    """Canonical preset names (sorted)."""
    return sorted(EXTENTS)


def resolve_extent(extent: str | Sequence[float] | None) -> list[float] | None:
    """Resolve a PlotSpec extent to ``[lon0, lon1, lat0, lat1]``.

    Accepts a preset name (``\"Canada\"``, ``\"bc\"``, …), an alias, or an
    explicit four-float sequence. Returns ``None`` when ``extent`` is ``None``.
    """
    if extent is None:
        return None
    if isinstance(extent, str):
        key = _slug(extent)
        key = _ALIASES.get(key, key)
        if key not in EXTENTS:
            known = ", ".join(list_extents())
            raise ValueError(
                f"Unknown extent {extent!r}. Use a lon/lat list [lon0, lon1, lat0, lat1] or one of: {known}"
            )
        return list(EXTENTS[key])
    if isinstance(extent, Sequence) and not isinstance(extent, (str, bytes)):
        vals = [float(v) for v in extent]
        if len(vals) != 4:
            raise ValueError(f"extent list must have 4 values [lon0, lon1, lat0, lat1], got {len(vals)}")
        lon0, lon1, lat0, lat1 = vals
        if lon1 < lon0:
            raise ValueError(f"extent lon1 ({lon1}) must be >= lon0 ({lon0})")
        if lat1 < lat0:
            raise ValueError(f"extent lat1 ({lat1}) must be >= lat0 ({lat0})")
        return [lon0, lon1, lat0, lat1]
    raise TypeError(f"extent must be str, sequence of 4 floats, or None; got {type(extent).__name__}")


def lonlat_bbox_sample(
    lon0: float,
    lon1: float,
    lat0: float,
    lat1: float,
    *,
    n_edge: int = 9,
) -> tuple[np.ndarray, np.ndarray]:
    """Sample corners + edge points of a lon/lat bbox (aether intersects style)."""
    n = max(int(n_edge), 2)
    west = np.full(n, lon0)
    east = np.full(n, lon1)
    south = np.full(n, lat0)
    north = np.full(n, lat1)
    lat_line = np.linspace(lat0, lat1, n)
    lon_line = np.linspace(lon0, lon1, n)
    lon = np.concatenate([west, east, lon_line, lon_line])
    lat = np.concatenate([lat_line, lat_line, south, north])
    return lon, lat


def projected_limits(
    ax: Any,
    lon0: float,
    lon1: float,
    lat0: float,
    lat1: float,
    *,
    n_edge: int = 9,
) -> tuple[float, float, float, float]:
    """Map a geographic bbox into ``ax.projection`` limits via edge sampling.

    Mirrors aether ``Grid.intersects_lonlat_bbox`` sampling so rotated / polar
    projections get a tight AABB in projected coordinates.
    """
    import cartopy.crs as ccrs

    plate = ccrs.PlateCarree()
    lon, lat = lonlat_bbox_sample(lon0, lon1, lat0, lat1, n_edge=n_edge)
    if not hasattr(ax, "projection"):
        return lon0, lon1, lat0, lat1
    pts = ax.projection.transform_points(plate, lon, lat)
    x = pts[:, 0]
    y = pts[:, 1]
    finite = np.isfinite(x) & np.isfinite(y)
    if not np.any(finite):
        return lon0, lon1, lat0, lat1
    return (
        float(np.min(x[finite])),
        float(np.max(x[finite])),
        float(np.min(y[finite])),
        float(np.max(y[finite])),
    )


def apply_extent(ax: Any, extent: str | Sequence[float] | None) -> list[float] | None:
    """Zoom a GeoAxes to a geographic bbox (aether.viz ``set_extent`` pattern).

    Always applies in ``PlateCarree`` so the same lon/lat box works for any
    cartopy axes projection. Returns the resolved ``[lon0, lon1, lat0, lat1]``
    or ``None`` when ``extent`` is unset.
    """
    resolved = resolve_extent(extent)
    if resolved is None:
        return None
    import cartopy.crs as ccrs

    lon0, lon1, lat0, lat1 = resolved
    plate = ccrs.PlateCarree()
    try:
        ax.set_extent([lon0, lon1, lat0, lat1], crs=plate)
    except (ValueError, TypeError):
        # Fallback: projected AABB from edge samples (polar / exotic CRS).
        x0, x1, y0, y1 = projected_limits(ax, lon0, lon1, lat0, lat1)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
    return resolved
