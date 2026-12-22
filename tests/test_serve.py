"""Tests for the boreal.plots.serve JSON-lines worker."""

from __future__ import annotations

import base64
import io
import json
from pathlib import Path
from types import SimpleNamespace

import boreal.io as bio
import numpy as np
import pytest
import xarray as xr

from boreal.plots.serve import handle_request, serve_stream

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


@pytest.fixture()
def sample_fst(tmp_path: Path) -> Path:
    path = tmp_path / "sample.std"
    lat = np.linspace(45.0, 56.0, 12, dtype=np.float32)
    lon = np.linspace(280.0, 295.0, 16, dtype=np.float32)
    data = (np.sin(np.deg2rad(lat))[:, None] * np.cos(np.deg2rad(lon))[None, :]).astype(np.float32)
    da = xr.DataArray(
        data,
        dims=("lat", "lon"),
        coords={"lat": lat, "lon": lon},
        name="TT",
        attrs={
            "fst_nomvar": "TT",
            "fst_typvar": "P",
            "fst_grtyp": "L",
            "fst_ip1": 12000,
            "fst_ip2": 0,
            "fst_ip3": 0,
            "fst_ig1": 100,
            "fst_ig2": 100,
            "fst_ig3": 4500,
            "fst_ig4": 28000,
            "fst_etiket": "TEST",
            "fst_dateo": 442998800,
            "fst_datev": 442998800,
            "units": "degC",
        },
    )
    bio.write_fst(xr.Dataset({"TT": da}), str(path), pack="ieee")
    return path


def test_map_mode_selects_requested_level(tmp_path: Path) -> None:
    path = tmp_path / "levels.std"
    lat = np.linspace(45.0, 56.0, 12, dtype=np.float32)
    lon = np.linspace(280.0, 295.0, 16, dtype=np.float32)
    da = xr.DataArray(
        np.stack(
            [
                np.full((12, 16), 10.0, dtype=np.float32),
                np.full((12, 16), 25.0, dtype=np.float32),
            ],
            axis=0,
        ),
        dims=("vertical", "lat", "lon"),
        coords={
            "vertical": xr.DataArray(
                np.array([1000.0, 500.0], dtype=np.float32),
                dims=("vertical",),
                attrs={"fst_ip1_kind": 2},
            ),
            "lat": lat,
            "lon": lon,
        },
        name="TT",
        attrs={
            "fst_nomvar": "TT",
            "fst_typvar": "P",
            "fst_grtyp": "L",
            "fst_ip2": 0,
            "fst_ip3": 0,
            "fst_ig1": 100,
            "fst_ig2": 100,
            "fst_ig3": 4500,
            "fst_ig4": 28000,
            "fst_etiket": "TEST",
            "fst_dateo": 442998800,
            "fst_datev": 442998800,
            "units": "degC",
        },
    )
    bio.write_fst(xr.Dataset({"TT": da}), str(path), pack="ieee")
    idx = bio.scan(str(path))
    tt_rows = [r for r in idx.rows if r["nomvar"].strip() == "TT"]
    assert len(tt_rows) == 2
    second = max(tt_rows, key=lambda r: int(r["addr"]))
    resp, _ = handle_request(
        {
            "id": 20,
            "op": "render",
            "mode": "map",
            "path": str(path),
            "nomvar": "TT",
            "ip1": int(second["ip1"]),
            "addr": int(second["addr"]),
        }
    )
    assert resp["ok"] is True, resp
    expected = float(bio.read_record(idx, idx.rows.index(second)).values.mean())
    assert abs(resp["stats"]["mean"] - expected) < 1e-4


def test_ping() -> None:
    resp, should_exit = handle_request({"id": 1, "op": "ping"})
    assert not should_exit
    assert resp["id"] == 1
    assert resp["ok"] is True
    assert "cmaps" in resp
    assert "auto" in resp["cmaps"]


def test_render_fast_and_map(sample_fst: Path) -> None:
    for mode in ("fast", "map"):
        resp, should_exit = handle_request(
            {
                "id": 7,
                "op": "render",
                "mode": mode,
                "path": str(sample_fst),
                "nomvar": "TT",
                "width_px": 640,
                "height_px": 360,
            }
        )
        assert not should_exit
        assert resp["id"] == 7
        assert resp["ok"] is True, resp
        assert resp["mode"] == mode
        raw = base64.b64decode(resp["png_b64"])
        assert raw.startswith(PNG_MAGIC)
        assert resp["stats"]["nan_pct"] == 0.0
        assert resp["stats"]["min"] is not None
        assert "quick_map" in resp["snippet"]


def test_rejects_descriptor_and_missing_file_without_crash(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_idx = SimpleNamespace(rows=[{"nomvar": "HY", "ip1": 0, "ip2": 0, "addr": 1}])
    monkeypatch.setattr("boreal.plots.serve._get_scan", lambda _path: fake_idx)
    monkeypatch.setattr(
        "boreal.plots.serve.bio.read_record",
        lambda _idx, _row: SimpleNamespace(values=np.ones((1, 1), dtype=np.float32)),
    )

    resp, _ = handle_request(
        {
            "id": 2,
            "op": "render",
            "mode": "fast",
            "path": "/fake/descriptor.std",
            "nomvar": "HY",
        }
    )
    assert resp["ok"] is False
    assert "not a 2D" in resp["error"]

    resp_missing, _ = handle_request(
        {
            "id": 3,
            "op": "render",
            "mode": "fast",
            "path": "/nonexistent/does_not_exist.std",
            "nomvar": "TT",
        }
    )
    assert resp_missing["ok"] is False
    assert resp_missing["id"] == 3


def test_serve_stream_multi_request_and_quit() -> None:
    req_lines = [
        json.dumps({"id": 10, "op": "ping"}),
        json.dumps({"id": 11, "op": "unknown_op"}),
        json.dumps({"id": 12, "op": "quit"}),
        json.dumps({"id": 13, "op": "ping"}),
    ]
    in_buf = io.StringIO("\n".join(req_lines) + "\n")
    out_buf = io.StringIO()
    serve_stream(in_buf, out_buf)
    lines = [json.loads(line) for line in out_buf.getvalue().splitlines() if line.strip()]
    assert [line["id"] for line in lines] == [10, 11, 12]
    assert lines[0]["ok"] is True
    assert lines[1]["ok"] is False
    assert lines[2]["ok"] is True
