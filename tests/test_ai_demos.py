"""Testes de demonstração ponta a ponta e equivalência numérica Python/CLI/REST/MCP."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

import coreminer
from coreminer.api import app
from coreminer.cli import main as cli_main
from coreminer.mcp_server import handle_jsonrpc_message

_DEMO_PATH = (
    Path(__file__).resolve().parents[1] / "examples" / "ai" / "demo_01_messy_spreadsheet_e2e.py"
)


def _load_demo() -> Any:
    spec = importlib.util.spec_from_file_location("demo_01_messy_spreadsheet_e2e", _DEMO_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_demo_01_messy_spreadsheet_end_to_end(tmp_path: Path) -> None:
    demo = _load_demo()
    summary = demo.run_demo(output_dir=tmp_path)

    assert "SUSPICIOUS_TEXT_IN_CELL" in summary["security_warnings_detected"]
    assert summary["flowsheet_valid"] is True
    assert summary["imported_cells_traced"] == 5
    assert summary["global_residual_tph"] < 1e-6
    assert summary["product_solids_tph"] == pytest.approx(120.0, abs=1e-3)
    assert summary["product_water_tph"] == pytest.approx(248.0, abs=1e-3)
    assert summary["product_p80_um"] < summary["imported_feed_p80_um"]
    assert summary["xlsx_report_bytes"] > 2000
    assert (tmp_path / "relatorio_coreminer.xlsx").is_file()
    assert (tmp_path / "projeto_coreminer.json").is_file()


def test_numerical_equivalence_across_python_cli_rest_and_mcp(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Entradas idênticas devem produzir resultados equivalentes entre Python, CLI, REST e MCP."""
    project = coreminer.iron_ore_project()
    proj_dict = project.model_dump(mode="json")

    # 1. Python Public API
    py_res = coreminer.simulate(project)
    py_conc = next(
        s for s in py_res.streams if s.source.unit == "filtro" and s.source.port == "underflow"
    )

    # 2. CLI
    proj_file = tmp_path / "iron_ore.json"
    proj_file.write_text(project.model_dump_json(), encoding="utf-8")
    assert cli_main(["simulate", str(proj_file), "--json"]) == 0
    cli_data = json.loads(capsys.readouterr().out)["result"]
    cli_conc = next(
        s
        for s in cli_data["streams"]
        if s["source"]["unit"] == "filtro" and s["source"]["port"] == "underflow"
    )

    # 3. REST API
    client = TestClient(app, base_url="http://127.0.0.1")
    rest_resp = client.post("/api/simulate", json=proj_dict)
    assert rest_resp.status_code == 200
    rest_data = rest_resp.json()
    rest_conc = next(
        s
        for s in rest_data["streams"]
        if s["source"]["unit"] == "filtro" and s["source"]["port"] == "underflow"
    )

    # 4. MCP Server (JSON-RPC)
    mcp_reply = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 99,
            "method": "tools/call",
            "params": {"name": "run_simulation", "arguments": {"project": proj_dict}},
        }
    )
    assert mcp_reply is not None
    mcp_data = mcp_reply["result"]["structuredContent"]["result"]
    mcp_conc = next(
        s
        for s in mcp_data["streams"]
        if s["source"]["unit"] == "filtro" and s["source"]["port"] == "underflow"
    )

    # Equivalência numérica estrita (< 1e-12) entre todas as 4 interfaces
    for other in (cli_conc, rest_conc, mcp_conc):
        assert other["solids_tph"] == pytest.approx(py_conc.solids_tph, rel=1e-12, abs=1e-12)
        assert other["water_tph"] == pytest.approx(py_conc.water_tph, rel=1e-12, abs=1e-12)
        assert other["p80_um"] == pytest.approx(py_conc.p80_um, rel=1e-12, abs=1e-12)
        assert other["fe_percent"] == pytest.approx(py_conc.fe_percent, rel=1e-12, abs=1e-12)
        assert other["fe_recovery_percent"] == pytest.approx(
            py_conc.fe_recovery_percent, rel=1e-12, abs=1e-12
        )
