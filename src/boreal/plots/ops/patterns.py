"""YAML path patterns and token fill."""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

from boreal.plots.ops.paths import patterns_yaml_path

_COMMENT_RX = re.compile(r"\s+#\s*n=\d+\s*$")
_TOKEN_RX = re.compile(r"\{([A-Z0-9]+)\}")


def strip_path_comment(path: str) -> str:
    """Remove trailing `` # n=N`` classifier annotations."""
    return _COMMENT_RX.sub("", path).rstrip()


def fill_template(
    template: str,
    *,
    run: str | int,
    lead: str | int | None = None,
    member: str | int | None = None,
    lead2: str | int | None = None,
) -> str:
    """Fill ``{YYYYMMDDZZ}``, ``{HHH}``, ``{HHH2}``, ``{MMM}``, ``{MMMM}``."""
    clean = strip_path_comment(template)
    run_s = str(run).strip()
    if len(run_s) != 10 or not run_s.isdigit():
        raise ValueError(f"run must be YYYYMMDDHH (10 digits), got {run!r}")

    mapping: dict[str, str] = {"YYYYMMDDZZ": run_s}
    if lead is not None:
        mapping["HHH"] = f"{int(lead):03d}"
    if lead2 is not None:
        mapping["HHH2"] = f"{int(lead2):03d}"
    if member is not None:
        m = str(member).strip()
        if m.isdigit():
            mapping["MMM"] = f"{int(m):03d}"
            mapping["MMMM"] = f"{int(m):04d}"
        else:
            mapping["MMM"] = m
            mapping["MMMM"] = m

    def _repl(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in mapping:
            raise ValueError(f"template needs {{{key}}} but it was not provided")
        return mapping[key]

    return _TOKEN_RX.sub(_repl, clean)


@lru_cache(maxsize=4)
def _load_yaml(path_str: str) -> dict[str, Any]:
    with Path(path_str).open(encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    if not isinstance(doc, dict):
        raise TypeError(f"patterns YAML must be a mapping, got {type(doc).__name__}")
    return doc


def load_patterns(path: Path | None = None) -> dict[str, Any]:
    p = path or patterns_yaml_path()
    return _load_yaml(str(p.resolve()))


def clear_patterns_cache() -> None:
    _load_yaml.cache_clear()


def list_suites(path: Path | None = None) -> list[str]:
    return sorted(load_patterns(path).keys())


def list_products(suite: str, path: Path | None = None) -> list[str]:
    doc = load_patterns(path)
    if suite not in doc:
        raise KeyError(f"Unknown suite {suite!r}; available={list_suites(path)[:20]}…")
    specs = doc[suite].get("specifications_by_file_group") or {}
    return sorted(specs.keys())


def _file_group(suite: str, product: str) -> str:
    """Accept short file_group or full ``{suite}_{file_group}`` product_key."""
    if product.startswith(f"{suite}_"):
        return product[len(suite) + 1 :]
    return product


def templates_for(
    suite: str,
    product: str,
    *,
    path: Path | None = None,
) -> list[str]:
    """Return cleaned path templates for a suite/product."""
    doc = load_patterns(path)
    if suite not in doc:
        raise KeyError(f"Unknown suite {suite!r}")
    fg = _file_group(suite, product)
    specs = doc[suite].get("specifications_by_file_group") or {}
    if fg not in specs:
        raise KeyError(f"Unknown product {product!r} for suite {suite!r}; file_groups={sorted(specs)[:20]}…")
    raw_paths = specs[fg].get("paths") or []
    return [strip_path_comment(str(p)) for p in raw_paths]
