"""Shared pytest fixtures — disable ledger by default to avoid writing home state."""

from __future__ import annotations

import pytest

from boreal.plots import ledger


@pytest.fixture(autouse=True)
def _disable_ledger_by_default(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("CMC_VIZ_LEDGER", "0")
    ledger.reset_enabled()
    yield
    ledger.reset_enabled()
