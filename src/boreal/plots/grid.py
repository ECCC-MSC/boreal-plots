"""Grid prep and U-grid subgrid policy (yin / yang / both)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import xarray as xr

from boreal.plots.spec import SUBGRIDS


@dataclass
class PlotReady:
    """Field + lon/lat ready for a map backend."""

    field: xr.DataArray
    lon: np.ndarray
    lat: np.ndarray
    grtyp: str | None
    subgrid: str
    yin_ny: int | None
    mode: str  # "geo" | "u_dual"
    extras: dict[str, Any] = field(default_factory=dict)


def _coord(da: xr.DataArray, *names: str) -> xr.DataArray | None:
    for name in names:
        if name in da.coords:
            return da.coords[name]
        if name in da.dims:
            return da[name]
    return None


def _as_2d_lonlat(
    lon: np.ndarray,
    lat: np.ndarray,
    shape: tuple[int, ...],
) -> tuple[np.ndarray, np.ndarray]:
    lon = np.asarray(lon)
    lat = np.asarray(lat)
    if lon.ndim == 2 and lat.ndim == 2:
        if lon.shape != shape or lat.shape != shape:
            raise ValueError(f"lon/lat shape {lon.shape}/{lat.shape} does not match field {shape}")
        return lon, lat
    if lon.ndim == 1 and lat.ndim == 1:
        if lat.size != shape[0] or lon.size != shape[1]:
            raise ValueError(f"1-D lat/lon sizes ({lat.size}, {lon.size}) do not match field {shape}")
        lon2, lat2 = np.meshgrid(lon, lat)
        return lon2, lat2
    raise ValueError(f"Unsupported lon/lat ndim: lon={lon.ndim}, lat={lat.ndim}")


def _yin_ny_of(da: xr.DataArray) -> int | None:
    for key in ("yin_ny",):
        if key in da.attrs and da.attrs[key] is not None:
            return int(da.attrs[key])
    for cname in ("rotated_pole_yin",):
        if cname in da.coords:
            stop = da.coords[cname].attrs.get("fst_y_slice_stop")
            if stop is not None:
                return int(stop)
    if "yin_ny" in da.coords:
        try:
            return int(np.asarray(da.coords["yin_ny"]).item())
        except (TypeError, ValueError):
            pass
    return None


def _is_u_grid(da: xr.DataArray, yin_ny: int | None) -> bool:
    grtyp = da.attrs.get("grtyp")
    if grtyp is not None and str(grtyp).upper() == "U":
        return True
    return yin_ny is not None


def _validate_yin_ny(yin_ny: int, ny: int) -> int:
    if yin_ny <= 0 or yin_ny >= ny:
        raise ValueError(f"Invalid yin_ny={yin_ny} for ny={ny}")
    return yin_ny


def prepare(
    da: xr.DataArray,
    *,
    subgrid: str = "yin",
    projection: str = "auto",
) -> PlotReady:
    """Prepare a 2-D field for map drawing.

    Parameters
    ----------
    da:
        Horizontal field (extra size-1 dims are squeezed).
    subgrid:
        U-grid policy: ``yin`` (default), ``yang``, or ``both``.
    projection:
        Reserved for later CRS routing; currently unused (always geographic).
    """
    del projection  # reserved
    if subgrid not in SUBGRIDS:
        raise ValueError(f"subgrid must be one of {sorted(SUBGRIDS)}, got {subgrid!r}")

    field = da.squeeze(drop=False)
    # Drop size-1 dims so we end at 2-D when possible
    squeeze_dims = [d for d in field.dims if field.sizes[d] == 1]
    if squeeze_dims:
        field = field.squeeze(squeeze_dims, drop=False)

    if field.ndim != 2:
        raise ValueError(f"Map field must be 2-D after selection/squeeze, got ndim={field.ndim} dims={field.dims}")

    lon_c = _coord(field, "lon", "longitude")
    lat_c = _coord(field, "lat", "latitude")
    if lon_c is None or lat_c is None:
        raise ValueError("Field needs lon/longitude and lat/latitude coordinates for map prep")

    lon, lat = _as_2d_lonlat(np.asarray(lon_c), np.asarray(lat_c), field.shape)
    yin_ny = _yin_ny_of(field)
    grtyp = field.attrs.get("grtyp")
    if grtyp is not None:
        grtyp = str(grtyp).upper()

    if not _is_u_grid(field, yin_ny):
        return PlotReady(
            field=field,
            lon=lon,
            lat=lat,
            grtyp=grtyp,
            subgrid=subgrid,
            yin_ny=None,
            mode="geo",
        )

    if yin_ny is None:
        raise ValueError("U-grid field requires yin_ny (attrs or rotated_pole_yin)")
    yin_ny = _validate_yin_ny(yin_ny, field.shape[0])
    y_dim = field.dims[0]

    if subgrid == "both":
        return PlotReady(
            field=field,
            lon=lon,
            lat=lat,
            grtyp=grtyp or "U",
            subgrid=subgrid,
            yin_ny=yin_ny,
            mode="u_dual",
        )

    if subgrid == "yin":
        sl = slice(0, yin_ny)
    else:
        sl = slice(yin_ny, None)

    return PlotReady(
        field=field.isel({y_dim: sl}),
        lon=lon[sl, :],
        lat=lat[sl, :],
        grtyp=grtyp or "U",
        subgrid=subgrid,
        yin_ny=yin_ny,
        mode="geo",
        extras={"panel": subgrid},
    )
