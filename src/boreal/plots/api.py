"""Public plot entry points (quick_map / plot / compose / batch)."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

import xarray as xr

from boreal.plots import ledger
from boreal.plots.batch import batch as _batch
from boreal.plots.compose import compose as _compose
from boreal.plots.meta import nomvar_of
from boreal.plots.plots.maps import plot_map, select_field
from boreal.plots.plots.series import plot_meteogram
from boreal.plots.plots.sounding import plot_hodograph, plot_tephigram
from boreal.plots.plots.spectra import plot_spectrum
from boreal.plots.spec import BACKENDS, PlotSpec, load_yaml, normalize

_MAP_KINDS = frozenset({"map"})
_SOUNDING_KINDS = frozenset({"tephigram", "hodograph"})
_SERIES_KINDS = frozenset({"meteogram"})
_SPECTRA_KINDS = frozenset({"spectrum"})


def _coerce_spec(spec: PlotSpec | dict[str, Any] | str | Path) -> PlotSpec:
    if isinstance(spec, PlotSpec):
        return spec
    if isinstance(spec, (str, Path)):
        return load_yaml(spec)
    if isinstance(spec, dict):
        return normalize(spec)
    raise TypeError(f"spec must be PlotSpec, dict, or path, got {type(spec).__name__}")


def _safe_nomvar(data: xr.DataArray | xr.Dataset, spec: PlotSpec) -> str | None:
    try:
        if spec.kind == "meteogram" and spec.vars:
            return spec.vars[0]
        if spec.kind == "map":
            return nomvar_of(select_field(data, spec))
    except Exception:
        pass
    return spec.var


def plot(
    data: xr.DataArray | xr.Dataset,
    spec: PlotSpec | dict[str, Any] | str | Path,
    *,
    backend: str | None = None,
    _ledger_method: str = "plot",
) -> Any:
    """Plot once from a PlotSpec.

    Supports ``kind`` in ``{map, tephigram, hodograph, meteogram, spectrum}``.
    """
    ps = _coerce_spec(spec)
    if backend is not None:
        ps = replace(ps, backend=backend)
    if ps.backend not in BACKENDS:
        raise ValueError(f"backend must be one of {sorted(BACKENDS)}, got {ps.backend!r}")

    ok, err = True, None
    try:
        if ps.kind in _MAP_KINDS:
            return plot_map(data, ps)
        if ps.kind == "tephigram":
            return plot_tephigram(data, ps)
        if ps.kind == "hodograph":
            return plot_hodograph(data, ps)
        if ps.kind == "meteogram":
            return plot_meteogram(data, ps)
        if ps.kind == "spectrum":
            return plot_spectrum(data, ps)
        raise ValueError(
            f"kind={ps.kind!r} not implemented yet; supported: "
            f"{sorted(_MAP_KINDS | _SOUNDING_KINDS | _SERIES_KINDS | _SPECTRA_KINDS)}"
        )
    except Exception as exc:
        ok, err = False, type(exc).__name__
        raise
    finally:
        ledger.record(
            method=_ledger_method,
            spec=ps,
            nomvar=_safe_nomvar(data, ps),
            ok=ok,
            error_type=err,
        )


def quick_map(
    data: xr.DataArray | xr.Dataset,
    *,
    var: str | None = None,
    level: Any = None,
    backend: str = "mpl",
    **opts: Any,
) -> Any:
    """Quick metadata-aware map (default subgrid=yin).

    ``backend='mpl'`` returns a matplotlib Figure; ``backend='hv'`` returns a
    HoloViews/GeoViews element for notebook display.
    """
    raw: dict[str, Any] = {"kind": "map", "backend": backend, **opts}
    if var is not None:
        raw["var"] = var
    if level is not None:
        raw["level"] = level
    return plot(data, raw, backend=backend, _ledger_method="quick_map")


def compose(
    data: Any,
    panels: Any,
    *,
    layout: str | list[int] | None = None,
    backend: str = "mpl",
    **opts: Any,
) -> Any:
    """Multipanel figure from a list of PlotSpecs or compose YAML (mpl)."""
    ok, err = True, None
    try:
        return _compose(data, panels, layout=layout, backend=backend, **opts)
    except Exception as exc:
        ok, err = False, type(exc).__name__
        raise
    finally:
        ledger.record(
            method="compose",
            kind="compose",
            backend=backend,
            ok=ok,
            error_type=err,
        )


def batch(
    data: xr.DataArray | xr.Dataset,
    spec: PlotSpec | dict[str, Any] | str | Path,
    *,
    dims: list[str] | None = None,
    workers: int = 1,
    out_dir: str | Path | None = None,
    backend: str = "mpl",
) -> list[Path]:
    """Cartesian product over dims; write one PNG per combo."""
    ps = _coerce_spec(spec)
    ok, err = True, None
    n_jobs: int | None = None
    try:
        paths = _batch(data, spec, dims=dims, workers=workers, out_dir=out_dir, backend=backend)
        n_jobs = len(paths)
        return paths
    except Exception as exc:
        ok, err = False, type(exc).__name__
        paths_attr = getattr(exc, "paths", None)
        if paths_attr is not None:
            n_jobs = len(paths_attr)
        raise
    finally:
        ledger.record(
            method="batch",
            spec=ps,
            backend=backend,
            batch_jobs=n_jobs,
            ok=ok,
            error_type=err,
        )
