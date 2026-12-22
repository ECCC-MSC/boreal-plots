"""Notebook helper smoke tests."""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

import boreal.plots as cv
from boreal.plots.nb import load_spec, mpl_inline, show


def test_show_returns_obj() -> None:
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    out = show(fig)
    assert out is fig
    plt.close(fig)


def test_mpl_inline_noop() -> None:
    mpl_inline()  # no IPython → no raise


def test_load_spec_alias(tmp_path) -> None:
    path = tmp_path / "s.yaml"
    path.write_text("kind: map\nvar: TT\n", encoding="utf-8")
    spec = load_spec(path)
    assert spec.kind == "map"
    assert spec.var == "TT"
    assert cv.load_spec is load_spec
