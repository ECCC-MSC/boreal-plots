"""Local JSONL usage ledger (no network). Default on; opt-out via CMC_VIZ_LEDGER=0."""

from __future__ import annotations

import json
import os
import warnings
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from boreal.plots.spec import PlotSpec

_SCHEMA_VERSION = 1
_warned = False
# None = follow env; True/False = process override
_force_enabled: bool | None = None


def _env_enabled() -> bool:
    raw = os.environ.get("CMC_VIZ_LEDGER", "").strip().lower()
    return raw not in ("0", "off", "false", "no")


def is_enabled() -> bool:
    if _force_enabled is not None:
        return _force_enabled
    return _env_enabled()


def enable() -> None:
    """Force ledger on for this process."""
    global _force_enabled
    _force_enabled = True


def disable() -> None:
    """Force ledger off for this process."""
    global _force_enabled
    _force_enabled = False


def reset_enabled() -> None:
    """Clear process override (tests); fall back to env."""
    global _force_enabled
    _force_enabled = None


def ledger_path() -> Path:
    override = os.environ.get("CMC_VIZ_LEDGER_PATH")
    if override:
        return Path(override).expanduser()
    xdg = os.environ.get("XDG_STATE_HOME")
    if xdg:
        return Path(xdg).expanduser() / "boreal-plots" / "ledger.jsonl"
    return Path.home() / ".local" / "state" / "boreal-plots" / "ledger.jsonl"


def _warn_once(exc: BaseException) -> None:
    global _warned
    if _warned:
        return
    _warned = True
    warnings.warn(f"boreal-plots ledger write failed (ignored): {exc}", UserWarning, stacklevel=3)


def reset_warn_flag() -> None:
    """Reset once-warn flag (tests)."""
    global _warned
    _warned = False


def event_from_spec(
    method: str,
    spec: PlotSpec | None = None,
    *,
    ok: bool = True,
    error_type: str | None = None,
    batch_jobs: int | None = None,
    nomvar: str | None = None,
    kind: str | None = None,
    backend: str | None = None,
) -> dict[str, Any]:
    """Build a schema-v1 ledger event dict."""
    overlays: list[str] | None = None
    subgrid: str | None = None
    if spec is not None:
        kind = kind or spec.kind
        backend = backend or spec.backend
        nomvar = nomvar if nomvar is not None else spec.var
        overlays = [str(o.get("type")) for o in (spec.overlays or []) if o.get("type")]
        subgrid = spec.subgrid
    return {
        "ts": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "version": _SCHEMA_VERSION,
        "method": method,
        "kind": kind,
        "backend": backend,
        "nomvar": nomvar,
        "overlays": overlays,
        "subgrid": subgrid,
        "batch_jobs": batch_jobs,
        "ok": bool(ok),
        "error_type": error_type,
    }


def record(
    method: str = "plot",
    *,
    kind: str | None = None,
    backend: str | None = None,
    nomvar: str | None = None,
    overlays: list[str] | None = None,
    subgrid: str | None = None,
    batch_jobs: int | None = None,
    ok: bool = True,
    error_type: str | None = None,
    spec: PlotSpec | None = None,
    path: Path | None = None,
    **_extra: Any,
) -> None:
    """Append one JSONL event. Never raises."""
    if not is_enabled():
        return
    try:
        if spec is not None:
            event = event_from_spec(
                method,
                spec,
                ok=ok,
                error_type=error_type,
                batch_jobs=batch_jobs,
                nomvar=nomvar,
                kind=kind,
                backend=backend,
            )
            if overlays is not None:
                event["overlays"] = overlays
        else:
            event = {
                "ts": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "version": _SCHEMA_VERSION,
                "method": method,
                "kind": kind,
                "backend": backend,
                "nomvar": nomvar,
                "overlays": overlays,
                "subgrid": subgrid,
                "batch_jobs": batch_jobs,
                "ok": bool(ok),
                "error_type": error_type,
            }
        dest = path or ledger_path()
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=True) + "\n")
    except Exception as exc:
        _warn_once(exc)


def summarize(path: Path | str | None = None) -> dict[str, Any]:
    """Return counts by method/kind/backend and total lines."""
    p = Path(path) if path is not None else ledger_path()
    methods: Counter[str] = Counter()
    kinds: Counter[str] = Counter()
    backends: Counter[str] = Counter()
    total = 0
    if not p.is_file():
        return {"total": 0, "method": {}, "kind": {}, "backend": {}, "path": str(p)}
    try:
        with p.open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                total += 1
                if obj.get("method"):
                    methods[str(obj["method"])] += 1
                if obj.get("kind"):
                    kinds[str(obj["kind"])] += 1
                if obj.get("backend"):
                    backends[str(obj["backend"])] += 1
    except OSError as exc:
        _warn_once(exc)
        return {"total": 0, "method": {}, "kind": {}, "backend": {}, "path": str(p), "error": str(exc)}
    return {
        "total": total,
        "method": dict(methods),
        "kind": dict(kinds),
        "backend": dict(backends),
        "path": str(p),
    }
