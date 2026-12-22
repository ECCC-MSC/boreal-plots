"""Parallel batch over dim cartesian products (mpl Agg workers)."""

from __future__ import annotations

import itertools
import re
import warnings
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np
import xarray as xr

from boreal.plots.meta import nomvar_of
from boreal.plots.plots.maps import select_field
from boreal.plots.spec import PlotSpec, load_yaml, normalize

_PLACEHOLDER_RX = re.compile(r"\{([^{}]+)\}")


class BatchError(RuntimeError):
    """One or more batch jobs failed; successful outputs may still exist."""

    def __init__(self, failures: list[tuple[str, BaseException]], paths: list[Path]) -> None:
        self.failures = failures
        self.paths = paths
        msgs = "; ".join(f"{k}: {type(e).__name__}: {e}" for k, e in failures)
        super().__init__(f"{len(failures)} batch job(s) failed: {msgs}")


def _coerce_spec(spec: PlotSpec | dict[str, Any] | str | Path) -> PlotSpec:
    if isinstance(spec, PlotSpec):
        return spec
    if isinstance(spec, (str, Path)):
        return load_yaml(spec)
    if isinstance(spec, dict):
        return normalize(spec)
    raise TypeError(f"spec must be PlotSpec, dict, or path, got {type(spec).__name__}")


def _resolve_template(spec: PlotSpec, out_dir: str | Path | None) -> str:
    if out_dir is not None:
        return str(out_dir)
    if spec.path_template:
        return spec.path_template
    if spec.savefig and spec.savefig.get("path"):
        return str(spec.savefig["path"])
    raise ValueError("batch requires out_dir, PlotSpec.path_template, or savefig.path")


def _require_placeholders(template: str, dims: list[str]) -> None:
    if not dims:
        return
    if not _PLACEHOLDER_RX.search(template):
        raise ValueError(f"path template must contain placeholders when dims={dims}; got {template!r}")


def _coord_values(data: xr.Dataset | xr.DataArray, dim: str) -> list[Any]:
    if isinstance(data, xr.Dataset):
        if dim in data.dims:
            return [v.item() if hasattr(v, "item") else v for v in data[dim].values]
        # try first data var
        for name in data.data_vars:
            da = data[name]
            if dim in da.dims or dim in da.coords:
                return [v.item() if hasattr(v, "item") else v for v in da[dim].values]
        raise KeyError(f"Dimension {dim!r} not found on Dataset; dims={list(data.dims)}")
    if dim not in data.dims and dim not in data.coords:
        raise KeyError(f"Dimension {dim!r} not found; dims={list(data.dims)}")
    return [v.item() if hasattr(v, "item") else v for v in data[dim].values]


def _alias_keys(dim: str, value: Any) -> dict[str, Any]:
    """Map dim name + aliases used in path templates."""
    out: dict[str, Any] = {dim: value}
    # lead / time aliases
    if dim in ("time", "lead", "forecast_period", "forecast_hour"):
        out.setdefault("lead", value)
        out.setdefault("time", value)
    # level aliases
    if dim in ("level", "vertical", "pressure", "plev", "isobaricInhPa"):
        out.setdefault("level", value)
        out.setdefault("vertical", value)
    return out


def _format_path(template: str, mapping: dict[str, Any]) -> str:
    """Format template supporting ``{name}`` and ``{name:fmt}``."""

    class _Map(dict):
        def __missing__(self, key: str) -> str:
            # allow format specs via split
            raise KeyError(key)

    # Use format_map with a dict that handles name:spec via string.Formatter
    try:
        return template.format_map(mapping)
    except KeyError as exc:
        raise KeyError(f"path template missing key {exc.args[0]!r}; available={sorted(mapping)}") from exc


def _job_sel(dims: list[str], values: tuple[Any, ...]) -> dict[str, Any]:
    return dict(zip(dims, values, strict=True))


def _build_jobs(
    data: xr.Dataset | xr.DataArray,
    spec: PlotSpec,
    dims: list[str],
    template: str,
) -> list[tuple[dict[str, Any], str, PlotSpec]]:
    if not dims:
        # single job
        mapping: dict[str, Any] = {}
        try:
            da = select_field(data, spec)
            nv = nomvar_of(da)
            if nv:
                mapping["nomvar"] = nv
        except Exception:
            if spec.var:
                mapping["nomvar"] = spec.var
        path = _format_path(template, mapping) if _PLACEHOLDER_RX.search(template) else template
        return [({}, path, spec)]

    axes = [_coord_values(data, d) for d in dims]
    jobs: list[tuple[dict[str, Any], str, PlotSpec]] = []
    for combo in itertools.product(*axes):
        sel = _job_sel(dims, combo)
        mapping: dict[str, Any] = {}
        for d, v in sel.items():
            mapping.update(_alias_keys(d, v))
        # nomvar from spec / field
        if spec.var:
            mapping.setdefault("nomvar", spec.var)
        else:
            try:
                da = select_field(data, replace(spec, sel={**spec.sel, **sel}))
                nv = nomvar_of(da)
                if nv:
                    mapping.setdefault("nomvar", nv)
            except Exception:
                mapping.setdefault("nomvar", "field")
        # numeric formatting helpers: convert numpy scalars
        clean = {k: (v.item() if isinstance(v, np.generic) else v) for k, v in mapping.items()}
        path = _format_path(template, clean)
        job_spec = replace(spec, sel={**spec.sel, **sel}, savefig=None, path_template=None)
        jobs.append((sel, path, job_spec))
    return jobs


def _init_worker() -> None:
    import matplotlib

    matplotlib.use("Agg")


def _run_one(
    data: xr.Dataset | xr.DataArray,
    spec: PlotSpec,
    path: str,
    backend: str,
) -> str:
    """Worker entry: plot one slice and save; return path string."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from boreal.plots.plots.maps import plot_map

    ps = replace(
        spec,
        backend=backend,
        savefig={"path": path, "dpi": (spec.savefig or {}).get("dpi", 100)},
    )
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig = plot_map(data, ps)
    plt.close(fig)
    return path


def batch(
    data: xr.Dataset | xr.DataArray,
    spec: PlotSpec | dict[str, Any] | str | Path,
    *,
    dims: list[str] | None = None,
    workers: int = 1,
    out_dir: str | Path | None = None,
    backend: str = "mpl",
) -> list[Path]:
    """Cartesian product over ``dims``; each job is an independent plot + save.

    On any failure, successful files are kept and :class:`BatchError` is raised
    after all jobs finish.
    """
    if backend != "mpl":
        raise ValueError("batch supports backend='mpl' only in M6")
    ps = _coerce_spec(spec)
    dim_list = list(dims or [])
    template = _resolve_template(ps, out_dir)
    _require_placeholders(template, dim_list)
    jobs = _build_jobs(data, ps, dim_list, template)

    paths: list[Path] = []
    failures: list[tuple[str, BaseException]] = []

    def _key(sel: dict[str, Any], path: str) -> str:
        return f"{sel or {}} -> {path}"

    if workers is None or workers <= 1:
        for sel, path, job_spec in jobs:
            try:
                written = _run_one(data, job_spec, path, backend)
                paths.append(Path(written))
            except BaseException as exc:
                warnings.warn(f"batch job failed {_key(sel, path)}: {exc}", UserWarning, stacklevel=2)
                failures.append((_key(sel, path), exc))
    else:
        with ProcessPoolExecutor(max_workers=int(workers), initializer=_init_worker) as pool:
            fut_map = {
                pool.submit(_run_one, data, job_spec, path, backend): (sel, path) for sel, path, job_spec in jobs
            }
            for fut in as_completed(fut_map):
                sel, path = fut_map[fut]
                try:
                    written = fut.result()
                    paths.append(Path(written))
                except BaseException as exc:
                    warnings.warn(f"batch job failed {_key(sel, path)}: {exc}", UserWarning, stacklevel=2)
                    failures.append((_key(sel, path), exc))

    paths_sorted = sorted(paths, key=lambda p: str(p))
    if failures:
        raise BatchError(failures, paths_sorted)
    return paths_sorted
