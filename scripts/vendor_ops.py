#!/usr/bin/env python3
"""Vendor fst-classifier-mojo ops catalog into data/ops/."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from boreal.plots.site_config import get as site_get

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "ops"
DEFAULT_UPSTREAM = Path(site_get("classifier_root") or ".cmc-no-site-root")
SAMPLE_MAX_ROWS = 500


def _upstream() -> Path:
    raw = os.environ.get("UPSTREAM") or os.environ.get("CMC_VIZ_OPS_UPSTREAM")
    return Path(raw) if raw else DEFAULT_UPSTREAM


def _git_rev(repo: Path) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        )
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _find_parquet(upstream: Path) -> Path:
    for cand in (upstream / "all_unique.parquet", upstream / "out_suites" / "all_unique.parquet"):
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"all_unique.parquet not found under {upstream}")


def _write_sample(src: Path, dest: Path) -> int:
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    table = pq.read_table(src)
    mask = pc.and_(
        pc.equal(table["suite"], "gdps_20260317"),
        pc.equal(table["nomvar"], "TT"),
    )
    filtered = table.filter(mask)
    if filtered.num_rows == 0:
        # fallback: any TT rows
        filtered = table.filter(pc.equal(table["nomvar"], "TT"))
    n = min(SAMPLE_MAX_ROWS, filtered.num_rows)
    sample = filtered.slice(0, n)
    dest.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(sample, dest)
    return n


def main() -> int:
    upstream = _upstream()
    if not upstream.is_dir():
        print(f"upstream not found: {upstream}", file=sys.stderr)
        return 1

    yaml_src = upstream / "fst_path_patterns.yaml"
    if not yaml_src.is_file():
        print(f"missing {yaml_src}", file=sys.stderr)
        return 1

    OUT.mkdir(parents=True, exist_ok=True)
    yaml_dst = OUT / "fst_path_patterns.yaml"
    shutil.copy2(yaml_src, yaml_dst)
    print(f"copied {yaml_src} -> {yaml_dst}")

    pq_src = _find_parquet(upstream)
    pq_dst = OUT / "all_unique.parquet"
    shutil.copy2(pq_src, pq_dst)
    print(f"copied {pq_src} -> {pq_dst} ({pq_dst.stat().st_size} bytes)")

    sample_dst = OUT / "all_unique.sample.parquet"
    n = _write_sample(pq_src, sample_dst)
    print(f"wrote {sample_dst} ({n} rows, {sample_dst.stat().st_size} bytes)")

    rev = _git_rev(upstream)
    lines = [
        f"vendored_at={datetime.now(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')}",
        f"upstream={upstream}",
    ]
    if rev:
        lines.append(f"upstream_commit={rev}")
    source = OUT / "SOURCE.txt"
    source.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {source}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
