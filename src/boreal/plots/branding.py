"""ECCC figure chrome — official bilingual lockup image."""

from __future__ import annotations

from functools import lru_cache
from importlib import resources
from pathlib import Path
from typing import Any

import matplotlib.image as mpimg
import numpy as np


@lru_cache(maxsize=1)
def _logo_array() -> np.ndarray:
    """Load packaged ``ECCC_logo.png`` (flag + EN | FR)."""
    try:
        ref = resources.files("boreal.plots.assets").joinpath("ECCC_logo.png")
        with resources.as_file(ref) as path:
            return mpimg.imread(path)
    except (FileNotFoundError, ModuleNotFoundError, TypeError, AttributeError):
        path = Path(__file__).resolve().parent / "assets" / "ECCC_logo.png"
        return mpimg.imread(path)


def add_eccc_lockup(
    fig: Any,
    *,
    x: float = 0.99,
    y: float = 0.985,
    width: float = 0.30,
) -> Any:
    """Place the packaged ECCC logo at the top-right of ``fig``.

    Uses a dedicated invisible axes so ``bbox_inches='tight'`` keeps the logo
    (AnnotationBbox in figure-fraction coords is often dropped from the tight
    bbox for cartopy figures).
    """
    logo = _logo_array()
    ih, iw = int(logo.shape[0]), int(logo.shape[1])
    aspect = ih / float(iw)

    # Figure-fraction box: right-aligned, thin header strip
    w = width
    h = w * aspect * (fig.get_figwidth() / max(fig.get_figheight(), 0.1))
    # Clamp height so it stays a slim header (~3–4% of figure height)
    h = float(min(max(h, 0.028), 0.055))
    left = x - w
    bottom = y - h
    ax = fig.add_axes([left, bottom, w, h], anchor="NE")
    ax.imshow(logo, aspect="equal", interpolation="nearest")
    ax.set_axis_off()
    ax.set_zorder(200)
    ax.patch.set_alpha(0.0)
    return ax
