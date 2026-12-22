"""PlotSpec normalize / YAML load (config-schema v1)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any

import yaml

from boreal.plots.extents import resolve_extent

KINDS = frozenset({"map", "tephigram", "hodograph", "meteogram", "spectrum", "series"})
BACKENDS = frozenset({"mpl", "hv"})
SUBGRIDS = frozenset({"yin", "yang", "both"})
OVERLAY_TYPES = frozenset({"isolines", "barbs", "extrema", "contour", "stream"})
ORIGIN_ALIASES = {
    "geomet": "geomet",
    "spi": "spi",
    "cmc_wms": "cmc_wms",
    "cmc-wms": "cmc_wms",
    "cmcwms": "cmc_wms",
    "cmds": "cmc_wms",
}

_KNOWN_KEYS = frozenset(
    {
        "version",
        "kind",
        "backend",
        "var",
        "title",
        "subtitle",
        "brand",
        "strict",
        "sel",
        "isel",
        "time",
        "level",
        "member",
        "cmap",
        "cmap_origin",
        "vmin",
        "vmax",
        "norm",
        "levels",
        "extend",
        "projection",
        "subgrid",
        "coastlines",
        "gridlines",
        "features",
        "mesh",
        "overlays",
        "colorbar",
        "extent",
        "savefig",
        "path_template",
        # kind-specific keys
        "point",
        "p_top",
        "p_bottom",
        "rings",
        "colors_by_height",
        "show_parcel",
        "unit",
        "wavenumber",
        "vars",
        "experimental",
        "k_ref_slope",
    }
)


@dataclass
class PlotSpec:
    """Normalized plot configuration (config-schema v1)."""

    version: int = 1
    kind: str = "map"
    backend: str = "mpl"
    var: str | None = None
    title: str | None = None
    subtitle: str | None = None
    brand: bool = True
    strict: bool = True
    sel: dict[str, Any] = field(default_factory=dict)
    isel: dict[str, Any] = field(default_factory=dict)
    time: Any = None
    level: Any = None
    member: Any = None
    cmap: str | None = None
    cmap_origin: str | None = None
    vmin: float | None = None
    vmax: float | None = None
    norm: str | None = None
    levels: list[Any] | int | None = None
    extend: str = "neither"
    projection: str = "auto"
    subgrid: str = "yin"
    coastlines: bool = True
    gridlines: bool = True
    features: list[Any] = field(default_factory=list)
    mesh: bool = False
    overlays: list[dict[str, Any]] = field(default_factory=list)
    colorbar: bool | dict[str, Any] = True
    extent: list[float] | str | None = None
    savefig: dict[str, Any] | None = None
    path_template: str | None = None
    point: dict[str, Any] | None = None
    p_top: float | None = None
    p_bottom: float | None = None
    rings: list[float] | None = None
    colors_by_height: bool = False
    show_parcel: bool = False
    unit: str | None = None
    wavenumber: Any = None
    vars: list[str] | None = None
    experimental: bool = False
    k_ref_slope: float | None = None


@dataclass
class ComposeDocument:
    """Multipanel compose configuration (layout drawing in M6)."""

    version: int = 1
    layout: str | list[int] = "1x1"
    backend: str = "mpl"
    panels: list[PlotSpec | None] = field(default_factory=list)
    suptitle: str | None = None
    share_colorbar: bool = False
    panel_labels: bool = False
    brand: bool = True
    sharex: bool = False
    sharey: bool = False
    savefig: dict[str, Any] | None = None


def _canonical_origin(value: str | None) -> str | None:
    if value is None:
        return None
    key = str(value).strip().lower().replace(" ", "_").replace("-", "_")
    # cmc_wms already underscore; also accept cmc-wms via replace above → cmc_wms
    if key in ORIGIN_ALIASES:
        return ORIGIN_ALIASES[key]
    # try with hyphens restored for alias table
    hyphen = str(value).strip().lower().replace(" ", "-")
    if hyphen in ORIGIN_ALIASES:
        return ORIGIN_ALIASES[hyphen]
    raise ValueError(f"cmap_origin must be geomet|spi|cmc_wms, got {value!r}")


def _validate_overlays(overlays: Any) -> list[dict[str, Any]]:
    if overlays is None:
        return []
    if not isinstance(overlays, list):
        raise ValueError("overlays must be a list")
    out: list[dict[str, Any]] = []
    for i, entry in enumerate(overlays):
        if not isinstance(entry, dict):
            raise ValueError(f"overlays[{i}] must be a mapping")
        otype = entry.get("type")
        if otype not in OVERLAY_TYPES:
            raise ValueError(f"overlays[{i}].type must be one of {sorted(OVERLAY_TYPES)}, got {otype!r}")
        item = dict(entry)
        if otype == "contour":
            item["type"] = "isolines"  # synonym
            otype = "isolines"
        if otype == "barbs":
            has_uv = item.get("u") is not None and item.get("v") is not None
            has_sd = item.get("speed") is not None and item.get("direction") is not None
            if not has_uv and not has_sd:
                raise ValueError(f"overlays[{i}] barbs require u+v or speed+direction")
        if otype == "stream" and (item.get("u") is None or item.get("v") is None):
            raise ValueError(f"overlays[{i}] stream require u+v")
        if otype == "isolines" and "simplify" not in item:
            # 0.35 collapses regional contours to 2-pt diagonals — default off
            item["simplify"] = 0.0
        if otype == "isolines" and "color" not in item:
            item["color"] = "k"
        out.append(item)
    return out


def _merge_selection_shortcuts(raw: dict[str, Any]) -> dict[str, Any]:
    """Copy time/level/member into sel when not already set."""
    data = dict(raw)
    sel = dict(data.get("sel") or {})
    for key in ("time", "level", "member"):
        if data.get(key) is not None and key not in sel:
            sel[key] = data[key]
    data["sel"] = sel
    return data


def normalize(obj: PlotSpec | dict[str, Any]) -> PlotSpec:
    """Normalize a dict or PlotSpec into a validated PlotSpec."""
    if isinstance(obj, PlotSpec):
        return obj
    if not isinstance(obj, dict):
        raise TypeError(f"normalize expects dict or PlotSpec, got {type(obj).__name__}")

    strict = bool(obj.get("strict", True))
    unknown = sorted(set(obj) - _KNOWN_KEYS)
    if unknown and strict:
        raise ValueError(f"Unknown PlotSpec keys: {unknown}")

    data = {k: v for k, v in obj.items() if k in _KNOWN_KEYS}
    data = _merge_selection_shortcuts(data)

    if "cmap_origin" in data:
        data["cmap_origin"] = _canonical_origin(data["cmap_origin"])

    if "overlays" in data:
        data["overlays"] = _validate_overlays(data["overlays"])

    if "extent" in data:
        data["extent"] = resolve_extent(data["extent"])

    # Build with defaults, then overlay provided fields
    field_names = {f.name for f in fields(PlotSpec)}
    kwargs = {k: v for k, v in data.items() if k in field_names}
    spec = PlotSpec(**kwargs)

    if spec.kind not in KINDS:
        raise ValueError(f"kind must be one of {sorted(KINDS)}, got {spec.kind!r}")
    if spec.backend not in BACKENDS:
        raise ValueError(f"backend must be one of {sorted(BACKENDS)}, got {spec.backend!r}")
    if spec.subgrid not in SUBGRIDS:
        raise ValueError(f"subgrid must be one of {sorted(SUBGRIDS)}, got {spec.subgrid!r}")
    if not isinstance(spec.sel, dict):
        raise ValueError("sel must be a mapping")
    if not isinstance(spec.isel, dict):
        raise ValueError("isel must be a mapping")

    return spec


def _load_yaml_mapping(path: str | Path) -> Any:
    p = Path(path)
    with p.open(encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    return doc


def load_yaml(path: str | Path) -> PlotSpec:
    """Load a single-panel PlotSpec YAML.

    Compose documents (top-level ``panels``) must use :func:`load_compose`.
    """
    doc = _load_yaml_mapping(path)
    if doc is None:
        raise ValueError(f"Empty YAML: {path}")
    if isinstance(doc, list):
        raise ValueError(f"{path}: YAML list is a compose document; use boreal.plots.spec.load_compose()")
    if not isinstance(doc, dict):
        raise TypeError(f"{path}: expected mapping, got {type(doc).__name__}")
    if "panels" in doc:
        raise ValueError(f"{path}: compose document has 'panels'; use boreal.plots.spec.load_compose()")
    return normalize(doc)


def _normalize_panel(entry: Any) -> PlotSpec | None:
    if entry is None:
        return None
    return normalize(entry)


def load_compose(path: str | Path) -> ComposeDocument:
    """Load a compose YAML document (panels + layout options)."""
    doc = _load_yaml_mapping(path)
    if doc is None:
        raise ValueError(f"Empty YAML: {path}")
    if isinstance(doc, list):
        panels = [_normalize_panel(p) for p in doc]
        return ComposeDocument(panels=panels)
    if not isinstance(doc, dict):
        raise TypeError(f"{path}: expected mapping or list, got {type(doc).__name__}")
    if "panels" not in doc:
        raise ValueError(f"{path}: compose document requires 'panels' (or a YAML list)")
    panels_raw = doc["panels"]
    if not isinstance(panels_raw, list):
        raise ValueError("panels must be a list")
    backend = doc.get("backend", "mpl")
    if backend not in BACKENDS:
        raise ValueError(f"backend must be one of {sorted(BACKENDS)}, got {backend!r}")
    panels = [_normalize_panel(p) for p in panels_raw]
    return ComposeDocument(
        version=int(doc.get("version", 1)),
        layout=doc.get("layout", "1x1"),
        backend=backend,
        panels=panels,
        suptitle=doc.get("suptitle"),
        share_colorbar=bool(doc.get("share_colorbar", False)),
        panel_labels=bool(doc.get("panel_labels", False)),
        brand=bool(doc.get("brand", True)),
        sharex=bool(doc.get("sharex", False)),
        sharey=bool(doc.get("sharey", False)),
        savefig=doc.get("savefig"),
    )


def to_dict(spec: PlotSpec) -> dict[str, Any]:
    """Serialize a PlotSpec to a plain dict (tests / debugging)."""
    return asdict(spec)
