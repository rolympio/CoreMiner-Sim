"""Testes do servidor MCP oficial (JSON-RPC 2.0: stdio + Streamable HTTP /mcp)."""

from __future__ import annotations

import base64
import io
import json
from typing import Any

from fastapi.testclient import TestClient

from coreminer.api import app
from coreminer.example import example_project
from coreminer.mcp_server import MCP_PROTOCOL_VERSION, TOOL_SPECS, handle_jsonrpc_message
from coreminer.user_models import user_models_disabled


def _call_tool(name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
    resp = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments or {}},
        }
    )
    assert resp is not None
    return resp


def test_mcp_initialize_ping_and_tools_list() -> None:
    init = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init is not None
    assert init["result"]["protocolVersion"] == MCP_PROTOCOL_VERSION
    assert init["result"]["serverInfo"]["name"] == "coreminer-mcp"

    assert handle_jsonrpc_message({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None

    ping = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 2, "method": "ping"})
    assert ping == {"jsonrpc": "2.0", "id": 2, "result": {}}

    listed = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
    assert listed is not None
    assert len(listed["result"]["tools"]) == len(TOOL_SPECS)


def test_mcp_equipment_simulation_sensitivity_benchmark_and_export() -> None:
    eq = _call_tool("list_equipment_models")
    assert eq["result"]["isError"] is False
    assert eq["result"]["structuredContent"]["count"] >= 55
    # Confirma que o ContextVar não vazou estado global após a chamada MCP
    assert user_models_disabled() is False

    params = _call_tool("get_model_parameters", {"type_id": "grinding.plitt_cyclone"})
    assert params["result"]["isError"] is False
    assert "cyclone_cm" in params["result"]["structuredContent"]["params_schema"]["properties"]

    proj = example_project().model_dump(mode="json")
    val = _call_tool("validate_flowsheet", {"project": proj})
    assert val["result"]["structuredContent"]["valid"] is True

    sim = _call_tool("run_simulation", {"project": proj})
    assert sim["result"]["isError"] is False
    sc = sim["result"]["structuredContent"]
    assert sc["result"]["iterations"] == 12
    assert sc["result"]["global_residual_tph"] < 1e-6
    assert "não validados com dados industriais reais" in sc["validation_notice"]

    sens = _call_tool(
        "run_sensitivity_analysis",
        {"project": proj, "unit_id": "ciclone", "parameter": "d50c_um", "values": [100.0, 150.0]},
    )
    assert len(sens["result"]["structuredContent"]["points"]) == 2

    bench = _call_tool("run_benchmark")
    assert bench["result"]["structuredContent"]["tier"] == "tier-1-verification"

    exp = _call_tool("export_project_report", {"project": proj, "format": "csv"})
    assert exp["result"]["structuredContent"]["size_bytes"] > 200


def test_mcp_inspect_import_and_streamable_http_endpoint() -> None:
    csv_raw = b"size_um;passing_pct\n1000;95\n500;72\n250;45\n125;20\n"
    b64 = base64.b64encode(csv_raw).decode("ascii")

    insp = _call_tool("inspect_dataset", {"filename": "lab.csv", "file_base64": b64})
    assert insp["result"]["isError"] is False
    assert "untrusted_data_notice" in insp["result"]["structuredContent"]

    imp = _call_tool(
        "import_dataset",
        {
            "filename": "lab.csv",
            "file_base64": b64,
            "size_col": 1,
            "value_col": 2,
            "first_data_row": 2,
            "size_unit": "um",
            "distribution_kind": "cumulative_passing_pct",
            "total_solids_tph": 120.0,
            "water_tph": 60.0,
        },
    )
    assert imp["result"]["isError"] is False
    assert imp["result"]["structuredContent"]["total_solids_tph"] == 120.0

    # Valida também transporte Streamable HTTP montado em POST /mcp
    client = TestClient(app, base_url="http://127.0.0.1")
    http_resp = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 10, "method": "tools/list", "params": {}},
    )
    assert http_resp.status_code == 200
    body = http_resp.json()
    assert body["id"] == 10
    assert len(body["result"]["tools"]) == len(TOOL_SPECS)

    # Notificação MCP retorna 202 sem corpo.
    notif = client.post("/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert notif.status_code == 202


def test_mcp_unknown_tool_and_error_handling() -> None:
    bad = _call_tool("ferramenta_inexistente")
    assert bad["error"]["code"] == -32601

    err = _call_tool(
        "validate_dataset", {"apertures_um": [1000.0, 500.0], "passing_percent": [50.0, 80.0]}
    )
    assert err["result"]["isError"] is False
    assert err["result"]["structuredContent"]["valid"] is False
    # Confirma serialização JSON válida no conteúdo textual
    parsed = json.loads(io.StringIO(err["result"]["content"][0]["text"]).read())
    assert parsed["valid"] is False

    # HTTP /mcp deve bloquear file_path (prevenção de Local File Read) e validar params não-dict
    client = TestClient(app, base_url="http://127.0.0.1")
    blocked = client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 20,
            "method": "tools/call",
            "params": {"name": "inspect_dataset", "arguments": {"file_path": "pyproject.toml"}},
        },
    )
    assert blocked.status_code == 200
    assert blocked.json()["result"]["isError"] is True
    assert "proibido no transporte HTTP" in blocked.json()["result"]["content"][0]["text"]

    bad_params = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 21, "method": "tools/call", "params": ["not-a-dict"]},
    )
    assert bad_params.status_code == 200
    assert bad_params.json()["error"]["code"] == -32602
