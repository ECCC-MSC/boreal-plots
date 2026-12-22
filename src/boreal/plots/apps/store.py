"""Shared reactive state for Panel map+series apps."""

from __future__ import annotations

import param
import xarray as xr


class DataStore(param.Parameterized):
    """Filters + tap point for MapView / SeriesView."""

    ds = param.Parameter(default=None, doc="xr.Dataset with time + lat/lon")
    var = param.String(default="TT")
    time_dim = param.String(default="time")
    point_lon = param.Number(default=None, allow_None=True)
    point_lat = param.Number(default=None, allow_None=True)
    time_index = param.Integer(default=0, bounds=(0, None))

    def field_2d(self) -> xr.DataArray:
        if self.ds is None:
            raise ValueError("DataStore.ds is not set")
        da = self.ds[self.var] if self.var in self.ds else self.ds[next(iter(self.ds.data_vars))]
        if self.time_dim in da.dims:
            n = int(da.sizes[self.time_dim])
            idx = int(max(0, min(self.time_index, n - 1)))
            da = da.isel({self.time_dim: idx})
        return da.squeeze(drop=False)

    def series_1d(self) -> xr.DataArray | None:
        if self.ds is None or self.point_lon is None or self.point_lat is None:
            return None
        from boreal.plots.plots.sounding import sample_profile

        col = sample_profile(self.ds, {"lon": float(self.point_lon), "lat": float(self.point_lat)})
        if isinstance(col, xr.Dataset):
            da = col[self.var] if self.var in col else col[next(iter(col.data_vars))]
        else:
            da = col
        da = da.squeeze(drop=False)
        # prefer time series
        if self.time_dim in da.dims:
            return da
        for d in da.dims:
            if da.sizes[d] > 1:
                return da
        return da

    def set_point(self, lon: float, lat: float) -> None:
        self.param.update(point_lon=float(lon), point_lat=float(lat))
