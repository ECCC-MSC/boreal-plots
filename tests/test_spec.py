"""PlotSpec normalize / YAML tests."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from boreal.plots.spec import ComposeDocument, load_compose, load_yaml, normalize


def test_normalize_defaults() -> None:
    spec = normalize({"kind": "map", "var": "TT", "level": 850})
    assert spec.kind == "map"
    assert spec.backend == "mpl"
    assert spec.var == "TT"
    assert spec.level == 850
    assert spec.sel == {"level": 850}
    assert spec.subgrid == "yin"
    assert spec.strict is True


def test_normalize_passthrough() -> None:
    spec = normalize({"var": "UU"})
    assert normalize(spec) is spec


def test_unknown_key_strict() -> None:
    with pytest.raises(ValueError, match="Unknown PlotSpec keys"):
        normalize({"kind": "map", "not_a_key": 1})


def test_unknown_key_relaxed() -> None:
    spec = normalize({"kind": "map", "not_a_key": 1, "strict": False})
    assert spec.kind == "map"


def test_bad_subgrid() -> None:
    with pytest.raises(ValueError, match="subgrid"):
        normalize({"subgrid": "canada"})


def test_bad_backend() -> None:
    with pytest.raises(ValueError, match="backend"):
        normalize({"backend": "plotly"})


def test_cmap_origin_alias() -> None:
    spec = normalize({"cmap_origin": "cmc-wms"})
    assert spec.cmap_origin == "cmc_wms"


def test_overlay_type_validation() -> None:
    with pytest.raises(ValueError, match="overlays"):
        normalize({"overlays": [{"type": "streamlines"}]})
    spec = normalize({"overlays": [{"type": "isolines", "levels": 10}]})
    assert spec.overlays[0]["type"] == "isolines"


def test_load_yaml_roundtrip(tmp_path: Path) -> None:
    path = tmp_path / "tt.yaml"
    path.write_text(
        yaml.dump(
            {
                "version": 1,
                "kind": "map",
                "var": "TT",
                "level": 850,
                "coastlines": True,
            }
        ),
        encoding="utf-8",
    )
    spec = load_yaml(path)
    assert spec.var == "TT"
    assert spec.sel["level"] == 850


def test_load_yaml_rejects_compose(tmp_path: Path) -> None:
    path = tmp_path / "compose.yaml"
    path.write_text(
        yaml.dump({"layout": "2x2", "panels": [{"var": "TT"}, {"var": "UU"}]}),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="load_compose"):
        load_yaml(path)


def test_load_compose(tmp_path: Path) -> None:
    path = tmp_path / "compose.yaml"
    path.write_text(
        yaml.dump(
            {
                "version": 1,
                "layout": "2x2",
                "backend": "mpl",
                "panels": [{"kind": "map", "var": "TT"}, {"kind": "map", "var": "UU"}],
            }
        ),
        encoding="utf-8",
    )
    doc = load_compose(path)
    assert isinstance(doc, ComposeDocument)
    assert doc.layout == "2x2"
    assert len(doc.panels) == 2
    assert doc.panels[0].var == "TT"
