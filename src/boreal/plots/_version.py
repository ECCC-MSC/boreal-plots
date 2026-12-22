"""Package version (import ``boreal.plots``)."""

from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("boreal-plots")
except PackageNotFoundError:  # pragma: no cover - editable / source tree
    __version__ = "2026.10.0"
