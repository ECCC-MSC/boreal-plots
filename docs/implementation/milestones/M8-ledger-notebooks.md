# M8 — Ledger and notebook helpers

**Goal:** Local usage ledger on public APIs; Jupyter/marimo convenience helpers.

**Depends:** M2 (ideally after M3 so real methods exist)  
**Read:** [ledger.md](../ledger.md), [notebooks.md](../notebooks.md)

## In scope

- `boreal.plots.ledger.record` / enable / disable / summarize
- Wire `quick_*`, `plot`, `compose`, `batch` to ledger
- Default on; `CMC_VIZ_LEDGER=0` opt-out
- `boreal.plots.nb` helpers for display
- Spectrum plot kind MVP if not done earlier (`kind: spectrum` using boreal-stat)
- Meteogram MVP (`kind: meteogram`) if quick win

## Out of scope

- Remote telemetry
- Heavy marimo app framework

## Agent checklist

- [x] JSONL schema v1 as in ledger.md
- [x] Path: XDG state / env override
- [x] Failures never break plotting
- [x] Unit tests with tmp_path ledger
- [x] `summarize()` counts by method/kind
- [x] `nb.show` / inline helper
- [x] Update README privacy one-liner
- [x] Meteogram thin wrapper + tests
- [x] Spectrum deferred — needs boreal-stat as first-class pixi dep (not in current env)

## Acceptance

After `quick_map`, ledger file gains one JSON line; with `CMC_VIZ_LEDGER=0`, no
file writes.

## Files

`ledger.py`, `nb.py`, `plots/series.py`, tests
