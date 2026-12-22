"""Parquet find + path resolve / open."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from boreal.plots.ops.paths import ops_dir, parquet_path
from boreal.plots.ops.patterns import fill_template, templates_for
from boreal.plots.site_config import get as site_get


@lru_cache(maxsize=2)
def _load_table(path_str: str) -> Any:
    import pyarrow.parquet as pq

    return pq.read_table(path_str)


def clear_catalog_cache() -> None:
    _load_table.cache_clear()


def _table():
    return _load_table(str(parquet_path().resolve()))


_FILTER_COLS = frozenset(
    {
        "suite",
        "product_key",
        "run_id",
        "file_kind",
        "nomvar",
        "typvar",
        "etiket",
        "grtyp",
        "ip1",
        "ip3",
        "ip1_kind",
        "ip3_kind",
    }
)


def find(
    *,
    limit: int | None = 200,
    **filters: Any,
) -> list[dict[str, Any]]:
    """Filter vendored ``all_unique`` parquet; return list of row dicts.

    Requires parquet or sample. Equality filters on known columns
    (``nomvar``, ``suite``, ``grtyp``, …).
    """
    import pyarrow.compute as pc

    unknown = sorted(set(filters) - _FILTER_COLS)
    if unknown:
        raise ValueError(f"Unknown find filters: {unknown}; allowed={sorted(_FILTER_COLS)}")

    try:
        table = _table()
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"{exc} Offline YAML-only mode cannot run find(); use resolve_paths / list_suites."
        ) from exc

    mask = None
    for key, value in filters.items():
        if value is None:
            continue
        if key not in table.column_names:
            raise KeyError(f"Column {key!r} not in parquet")
        col = table[key]
        # stringify for string columns
        if hasattr(col.type, "value_type") or str(col.type) in ("string", "large_string"):
            part = pc.equal(col, str(value))
        else:
            part = pc.equal(col, value)
        mask = part if mask is None else pc.and_(mask, part)

    filtered = table if mask is None else table.filter(mask)
    if limit is not None:
        filtered = filtered.slice(0, int(limit))
    rows = filtered.to_pylist()
    return rows


def resolve_paths(
    suite: str,
    product: str,
    run: str | int,
    lead: str | int | None = None,
    member: str | int | None = None,
    lead2: str | int | None = None,
    *,
    exists_only: bool = False,
) -> list[Path]:
    """Instantiate YAML templates for suite/product into concrete paths.

    Works offline (YAML only). ``product`` may be a file_group or full product_key.
    """
    tmpls = templates_for(suite, product)
    out: list[Path] = []
    for tmpl in tmpls:
        # Skip templates that need tokens we don't have
        needs_hhh = "{HHH}" in tmpl
        needs_mmm = "{MMM}" in tmpl or "{MMMM}" in tmpl
        needs_hhh2 = "{HHH2}" in tmpl
        if needs_hhh and lead is None:
            continue
        if needs_mmm and member is None:
            continue
        if needs_hhh2 and lead2 is None and lead is None:
            continue
        try:
            filled = fill_template(
                tmpl,
                run=run,
                lead=lead,
                member=member,
                lead2=lead2 if lead2 is not None else lead,
            )
        except ValueError:
            continue
        path = Path(filled)
        if not path.is_absolute():
            root = site_get("ops_suites_root")
            if root:
                path = Path(root) / path
        if exists_only and not path.is_file():
            continue
        out.append(path)
    return out


def open(
    suite: str | None = None,
    product: str | None = None,
    run: str | int | None = None,
    lead: str | int | None = None,
    member: str | int | None = None,
    lead2: str | int | None = None,
    *,
    paths: list[str | Path] | None = None,
    exists_only: bool = True,
    **open_fst_kwargs: Any,
) -> list[Any]:
    """Resolve paths (or use ``paths``) and open with ``boreal.io.open_fst``."""
    import boreal.io

    if paths is None:
        if suite is None or product is None or run is None:
            raise ValueError("open() requires paths=... or suite+product+run")
        resolved = resolve_paths(
            suite,
            product,
            run,
            lead=lead,
            member=member,
            lead2=lead2,
            exists_only=exists_only,
        )
    else:
        resolved = [Path(p) for p in paths]
        if exists_only:
            resolved = [p for p in resolved if p.is_file()]

    if not resolved:
        raise FileNotFoundError("No FST paths to open (empty resolve or none exist)")
    return boreal.io.open_fst(resolved, **open_fst_kwargs)


def ops_root() -> Path:
    """Public alias for the active ops directory."""
    return ops_dir()
