"""Smoke import for the empty M1 scaffold."""

from __future__ import annotations

import boreal.plots


def test_import_version() -> None:
    assert isinstance(boreal.plots.__version__, str)
    assert boreal.plots.__version__
