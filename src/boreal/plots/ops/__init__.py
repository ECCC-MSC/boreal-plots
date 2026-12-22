"""Vendored ops catalog: find / resolve_paths / open."""

from __future__ import annotations

from boreal.plots.ops.catalog import find, open, ops_root, resolve_paths
from boreal.plots.ops.paths import clear_ops_cache, ops_dir
from boreal.plots.ops.patterns import fill_template, list_products, list_suites, strip_path_comment

__all__ = [
    "clear_ops_cache",
    "fill_template",
    "find",
    "list_products",
    "list_suites",
    "open",
    "ops_dir",
    "ops_root",
    "resolve_paths",
    "strip_path_comment",
]
