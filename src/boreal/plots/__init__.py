"""boreal-plots: opinionated plotting for CMC xarray cubes."""

from __future__ import annotations

from boreal.plots import batch as _batch_module
from boreal.plots import compose as _compose_module

# Load submodules before API re-exports so sys.modules keeps them
# (cv.batch / cv.compose are callables that shadow the module attributes).
# apps needs optional HoloViz/Panel — keep import soft for bare conda installs.
from boreal.plots import nb, ops
from boreal.plots._version import __version__
from boreal.plots.api import batch, compose, plot, quick_map
from boreal.plots.extents import apply_extent, list_extents, resolve_extent
from boreal.plots.nb import load_spec
from boreal.plots.spec import load_compose, load_yaml, normalize

try:
    from boreal.plots import apps as apps
except ImportError:  # pragma: no cover - missing optional panel stack
    apps = None  # type: ignore[assignment]

__all__ = [
    "__version__",
    "apply_extent",
    "apps",
    "batch",
    "compose",
    "list_extents",
    "load_compose",
    "load_spec",
    "load_yaml",
    "nb",
    "normalize",
    "ops",
    "plot",
    "quick_map",
    "resolve_extent",
]

# Keep module aliases referenced so imports are not stripped.
_ = (_batch_module, _compose_module)
