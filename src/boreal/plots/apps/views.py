"""MapView / SeriesView for tap → series Panel apps."""

from __future__ import annotations

import contextlib
from typing import Any

import holoviews as hv
import numpy as np
import panel as pn
import param

from boreal.plots.apps.store import DataStore


class MapView(param.Parameterized):
    """HV map with Tap stream updating DataStore lon/lat."""

    store = param.ClassSelector(class_=DataStore)

    def __init__(self, store: DataStore, **params: Any) -> None:
        self._pane = pn.pane.HoloViews(sizing_mode="stretch_both", min_height=360)
        super().__init__(store=store, **params)
        self._tap = hv.streams.Tap(x=None, y=None)
        self._tap.add_subscriber(self._on_tap)
        self.param.watch(self._update, ["store"], onlychanged=False)
        store.param.watch(self._update, ["var", "time_index", "ds"])
        self._update()

    def _on_tap(self, x: float | None = None, y: float | None = None, **_: Any) -> None:
        if x is None or y is None or not np.isfinite(x) or not np.isfinite(y):
            return
        self.store.set_point(float(x), float(y))

    def _update(self, *_: Any) -> None:
        import boreal.plots as cv

        da = self.store.field_2d()
        obj = cv.plot(da, {"kind": "map", "backend": "hv", "coastlines": True, "colorbar": True})
        # Attach tap to the element (or Overlay)
        try:
            self._tap.source = obj
        except Exception:
            # Overlay: use last element
            with contextlib.suppress(Exception):
                self._tap.source = obj.last if hasattr(obj, "last") else obj
        # Marker for current point
        if self.store.point_lon is not None and self.store.point_lat is not None:
            pts = hv.Points([(self.store.point_lon, self.store.point_lat)]).opts(color="red", size=10, marker="circle")
            obj = obj * pts
        self._pane.object = obj

    def panel(self) -> pn.viewable.Viewable:
        return self._pane


class SeriesView(param.Parameterized):
    """Time (or lead) series at the tapped point."""

    store = param.ClassSelector(class_=DataStore)

    def __init__(self, store: DataStore, **params: Any) -> None:
        self._pane = pn.pane.HoloViews(sizing_mode="stretch_width", min_height=220)
        self._label = pn.pane.Markdown("Click the map to sample a profile.")
        super().__init__(store=store, **params)
        store.param.watch(self._update, ["point_lon", "point_lat", "var", "ds", "time_dim"])
        self._update()

    def _update(self, *_: Any) -> None:
        da = self.store.series_1d()
        if da is None:
            self._pane.object = hv.Curve([])
            self._label.object = "Click the map to sample a profile."
            return
        dim = self.store.time_dim if self.store.time_dim in da.dims else da.dims[0]
        x = np.asarray(da[dim].values)
        y = np.asarray(da.values, dtype=float).ravel()
        if x.size != y.size:
            y = y[: x.size]
        curve = hv.Curve((x, y), kdims=[dim], vdims=[str(da.name or self.store.var)]).opts(
            color="steelblue", line_width=2, tools=["hover"]
        )
        self._pane.object = curve
        self._label.object = (
            f"**Point** lon={self.store.point_lon:.2f}, lat={self.store.point_lat:.2f} — `{self.store.var}`"
        )

    def panel(self) -> pn.viewable.Viewable:
        return pn.Column(self._label, self._pane, sizing_mode="stretch_width")


class TapSeriesApp(pn.viewable.Viewer):
    """Map + series Viewer (Panel serve entry)."""

    def __init__(self, store: DataStore, **params: Any) -> None:
        self._map = MapView(store)
        self._series = SeriesView(store)
        n_time = 1
        if store.ds is not None and store.time_dim in store.ds.dims:
            n_time = int(store.ds.sizes[store.time_dim])
        self._time = pn.widgets.IntSlider(label="Time index", start=0, end=max(0, n_time - 1), value=0)

        def _sync_time(event: Any) -> None:
            store.time_index = int(event.new)

        self._time.param.watch(_sync_time, "value")
        super().__init__(**params)

    def __panel__(self) -> pn.viewable.Viewable:
        body = pn.Column(
            self._time,
            pn.Row(self._map.panel(), self._series.panel(), sizing_mode="stretch_both"),
            sizing_mode="stretch_both",
        )
        try:
            import panel_material_ui as pmui

            return pmui.Page(title="boreal-plots tap → series", main=[body])
        except ImportError:
            return pn.Column(
                pn.pane.Markdown("# boreal-plots tap → series"),
                body,
                sizing_mode="stretch_both",
            )
