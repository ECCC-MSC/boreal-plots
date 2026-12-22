"""Locate vendored ops catalog directory."""

from __future__ import annotations

import os
from functools import lru_cache
from importlib import resources
from pathlib import Path

_YAML_NAME = "fst_path_patterns.yaml"
_FULL_PQ = "all_unique.parquet"
_SAMPLE_PQ = "all_unique.sample.parquet"


def _repo_data_ops() -> Path | None:
    # src/boreal/plots/ops/paths.py → parents[3] = repo root when editable
    here = Path(__file__).resolve()
    for parent in here.parents:
        cand = parent / "data" / "ops"
        if (cand / _YAML_NAME).is_file() or (cand / _SAMPLE_PQ).is_file():
            return cand
    return None


def _package_data_ops() -> Path | None:
    try:
        root = resources.files("boreal.plots") / "data" / "ops"
    except (TypeError, ModuleNotFoundError):
        return None
    # Traversable may not be a real Path; prefer as_file when needed
    try:
        p = Path(str(root))
        if (p / _YAML_NAME).is_file() or (p / _SAMPLE_PQ).is_file():
            return p
    except OSError:
        pass
    return None


@lru_cache(maxsize=1)
def ops_dir() -> Path:
    """Resolve ops catalog directory.

    Order: ``CMC_VIZ_OPS_DIR`` → parent of ``FST_PATH_PATTERNS`` →
    package ``boreal.plots/data/ops`` → repo ``data/ops/``.
    """
    env = os.environ.get("CMC_VIZ_OPS_DIR")
    if env:
        p = Path(env).expanduser().resolve()
        if not p.is_dir():
            raise FileNotFoundError(f"CMC_VIZ_OPS_DIR is not a directory: {p}")
        return p

    patterns = os.environ.get("FST_PATH_PATTERNS")
    if patterns:
        p = Path(patterns).expanduser().resolve()
        if p.is_file():
            return p.parent
        if p.is_dir():
            return p

    pkg = _package_data_ops()
    if pkg is not None:
        return pkg

    repo = _repo_data_ops()
    if repo is not None:
        return repo

    raise FileNotFoundError("No ops catalog found. Set CMC_VIZ_OPS_DIR or run `pixi run -e dev vendor-ops`.")


def patterns_yaml_path(directory: Path | None = None) -> Path:
    d = directory or ops_dir()
    # FST_PATH_PATTERNS may point at the file itself
    patterns = os.environ.get("FST_PATH_PATTERNS")
    if patterns:
        p = Path(patterns).expanduser().resolve()
        if p.is_file():
            return p
    path = d / _YAML_NAME
    if not path.is_file():
        raise FileNotFoundError(f"Missing {_YAML_NAME} in {d}")
    return path


def parquet_path(directory: Path | None = None, *, prefer_full: bool = True) -> Path:
    """Return full parquet if present, else sample."""
    d = directory or ops_dir()
    full = d / _FULL_PQ
    sample = d / _SAMPLE_PQ
    if prefer_full and full.is_file():
        return full
    if sample.is_file():
        return sample
    if full.is_file():
        return full
    raise FileNotFoundError(
        f"No parquet in {d} (expected {_FULL_PQ} or {_SAMPLE_PQ}). Run vendor-ops or set CMC_VIZ_OPS_DIR."
    )


def clear_ops_cache() -> None:
    """Clear cached ops_dir (tests)."""
    ops_dir.cache_clear()
