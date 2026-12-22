# Usage ledger

Internal mechanism to record which boreal-plots methods and plot kinds users invoke
most — for prioritization, not surveillance.

## Principles

- **Local only** — JSONL files on disk; no network.
- **Opt-out** — disabled when `CMC_VIZ_LEDGER=0` (or `off` / `false`).
- **Best-effort** — ledger errors never fail a plot (warn once).
- **Minimal PII** — no usernames required; no full file paths by default (optional hash).

## Default location

```text
$XDG_STATE_HOME/cmc-viz/ledger.jsonl
# fallback: ~/.local/state/cmc-viz/ledger.jsonl
# override: CMC_VIZ_LEDGER_PATH
```

## Event schema (one JSON object per line)

| Field | Type | Example |
|-------|------|---------|
| `ts` | ISO-8601 UTC | `2026-10-08T15:00:00Z` |
| `version` | int | `1` |
| `method` | str | `quick_map`, `plot`, `compose`, `batch` |
| `kind` | str | `map`, `tephigram`, … |
| `backend` | str | `mpl`, `hv` |
| `nomvar` | str \| null | `TT` |
| `overlays` | list[str] | `["isolines","barbs"]` |
| `subgrid` | str \| null | `yin` |
| `batch_jobs` | int \| null | `48` |
| `ok` | bool | `true` |
| `error_type` | str \| null | `GridError` |

No field values / arrays stored.

## API (planned)

```python
from boreal.plots.ledger import record, enable, disable, summarize

record(method="quick_map", kind="map", backend="mpl", nomvar="TT")
summarize()  # → counts table for maintainers
```

Public entry points call `record` in a `finally` with `ok` flag.

## Aggregation

Optional CLI later: `boreal-plots-ledger-summary` → top methods/kinds.
Not a dashboard in v1.

## Privacy note

Document in README that enabling the ledger writes local stats. Default **on**
for library users in CMC HPC contexts; set `CMC_VIZ_LEDGER=0` to disable.
(If product policy prefers default off, flip at M8 implementation — update this
doc in the same PR.)

**Locked for M8 implementation:** default **on**, opt-out via env.
