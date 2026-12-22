"""Jupyter / marimo display helpers."""

from __future__ import annotations

from typing import Any

from boreal.plots.spec import load_yaml

load_spec = load_yaml


def mpl_inline() -> None:
    """Best-effort ``%matplotlib inline``; no-op outside IPython."""
    try:
        from IPython import get_ipython

        ip = get_ipython()
        if ip is None:
            return
        ip.run_line_magic("matplotlib", "inline")
    except Exception:
        return


def show(obj: Any) -> Any:
    """Backend-agnostic display; returns ``obj`` for marimo / scripts."""
    try:
        from IPython.display import display

        display(obj)
    except Exception:
        pass
    return obj
