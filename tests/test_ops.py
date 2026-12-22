"""Ops catalog tests (sample parquet + YAML)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

import boreal.plots as cv
from boreal.plots.ops import (
    clear_ops_cache,
    fill_template,
    find,
    list_products,
    list_suites,
    resolve_paths,
    strip_path_comment,
)
from boreal.plots.ops.catalog import clear_catalog_cache
from boreal.plots.ops.paths import clear_ops_cache as clear_paths
from boreal.plots.ops.patterns import clear_patterns_cache

ROOT = Path(__file__).resolve().parents[1]
OPS = ROOT / "data" / "ops"


@pytest.fixture(autouse=True)
def _ops_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("CMC_VIZ_OPS_DIR", str(OPS))
    clear_paths()
    clear_patterns_cache()
    clear_catalog_cache()
    clear_ops_cache()
    yield
    clear_paths()
    clear_patterns_cache()
    clear_catalog_cache()


def test_list_suites_includes_gdps() -> None:
    suites = list_suites()
    assert "gdps_20260317" in suites


def test_list_products() -> None:
    products = list_products("gdps_20260317")
    assert "g1_gridpt_usr_prog_pres" in products


def test_strip_and_fill_tokens() -> None:
    raw = "suites/gdps/pres/{YYYYMMDDZZ}_{HHH}  # n=137"
    assert strip_path_comment(raw).endswith("{YYYYMMDDZZ}_{HHH}")
    filled = fill_template(raw, run="2026080100", lead=24)
    assert filled.endswith("2026080100_024")
    assert fill_template("{YYYYMMDDZZ}_{HHH}_{MMM}", run="2026080100", lead=3, member=7).endswith("2026080100_003_007")


def test_find_tt_gdps_sample() -> None:
    assert (OPS / "all_unique.sample.parquet").is_file()
    hits = find(nomvar="TT", suite="gdps_20260317", limit=50)
    assert len(hits) > 0
    assert all(h["nomvar"] == "TT" for h in hits)
    assert all(h["suite"] == "gdps_20260317" for h in hits)


def test_resolve_paths_pres() -> None:
    paths = resolve_paths(
        "gdps_20260317",
        "g1_gridpt_usr_prog_pres",
        run="2026080100",
        lead=24,
    )
    assert paths
    joined = " ".join(str(p) for p in paths)
    assert "2026080100_024" in joined
    assert "/pres/" in joined or "prog/pres" in joined
    # full product_key form
    paths2 = resolve_paths(
        "gdps_20260317",
        "gdps_20260317_g1_gridpt_usr_prog_pres",
        run="2026080100",
        lead=24,
    )
    assert paths2 == paths


def test_cv_ops_namespace() -> None:
    assert hasattr(cv, "ops")
    assert "gdps_20260317" in cv.ops.list_suites()


@pytest.mark.integration
def test_live_pres_exists() -> None:
    if os.environ.get("CMC_VIZ_OPS_LIVE") != "1":
        pytest.skip("set CMC_VIZ_OPS_LIVE=1 for live CMC FS check")
    paths = resolve_paths(
        "gdps_20260317",
        "g1_gridpt_usr_prog_pres",
        run="2026080100",
        lead=24,
        exists_only=True,
    )
    assert paths, "expected at least one existing FST path on CMC filesystem"
