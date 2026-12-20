"""Testes do servidor MCP oficial (JSON-RPC 2.0: stdio + Streamable HTTP /mcp)."""

from __future__ import annotations

import base64
import io
import json
from pathlib import Path
from typing import Any

import pytest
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


def test_mcp_read_bytes_limits_and_stdio_file_path(tmp_path: Path) -> None:
    from coreminer.mcp_server import _MAX_B64_LEN
    from coreminer.spreadsheet import MAX_BYTES

    # Sem file_base64 nem file_path
    missing = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 30,
            "method": "tools/call",
            "params": {"name": "inspect_dataset", "arguments": {}},
        },
        allow_file_path=True,
    )
    assert missing is not None
    assert missing["result"]["isError"] is True

    # file_base64 maior que _MAX_B64_LEN
    huge_b64 = _call_tool("inspect_dataset", {"file_base64": "A" * (_MAX_B64_LEN + 1)})
    assert huge_b64["result"]["isError"] is True
    assert "2 MB" in huge_b64["result"]["content"][0]["text"]

    # file_base64 decodificando para > MAX_BYTES
    over_raw = base64.b64encode(b"x" * (MAX_BYTES + 1)).decode("ascii")
    over_resp = _call_tool("inspect_dataset", {"file_base64": over_raw})
    assert over_resp["result"]["isError"] is True
    assert "2 MB" in over_resp["result"]["content"][0]["text"]

    # allow_file_path=True: caminho UNC bloqueado
    unc = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 31,
            "method": "tools/call",
            "params": {
                "name": "inspect_dataset",
                "arguments": {"file_path": r"\\evil-host\share\data.csv"},
            },
        },
        allow_file_path=True,
    )
    assert unc is not None
    assert unc["result"]["isError"] is True
    assert "UNC" in unc["result"]["content"][0]["text"]

    # Arquivo inexistente
    not_found = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 32,
            "method": "tools/call",
            "params": {
                "name": "inspect_dataset",
                "arguments": {"file_path": str(tmp_path / "nao_existe.csv")},
            },
        },
        allow_file_path=True,
    )
    assert not_found is not None
    assert not_found["result"]["isError"] is True

    # Extensão proibida (.py)
    py_file = tmp_path / "secret.py"
    py_file.write_text("x = 1\n", encoding="utf-8")
    bad_ext = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 33,
            "method": "tools/call",
            "params": {"name": "inspect_dataset", "arguments": {"file_path": str(py_file)}},
        },
        allow_file_path=True,
    )
    assert bad_ext is not None
    assert bad_ext["result"]["isError"] is True
    assert "Extensão não permitida" in bad_ext["result"]["content"][0]["text"]

    # Arquivo .csv acima de 2 MB
    big_csv = tmp_path / "big.csv"
    big_csv.write_bytes(b"a;b\n" + b"1;2\n" * 600_000)
    too_big = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 34,
            "method": "tools/call",
            "params": {"name": "inspect_dataset", "arguments": {"file_path": str(big_csv)}},
        },
        allow_file_path=True,
    )
    assert too_big is not None
    assert too_big["result"]["isError"] is True
    assert "2 MB" in too_big["result"]["content"][0]["text"]

    # Arquivo .csv válido
    good_csv = tmp_path / "good.csv"
    good_csv.write_text("Malha (mm);Passante (%)\n1,0;95,0\n0,5;60,0\n0,1;15,0\n", encoding="utf-8")
    ok = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 35,
            "method": "tools/call",
            "params": {"name": "inspect_dataset", "arguments": {"file_path": str(good_csv)}},
        },
        allow_file_path=True,
    )
    assert ok is not None
    assert ok["result"]["isError"] is False
    assert ok["result"]["structuredContent"]["inspection"]["selected_sheet"] == "CSV"


def test_mcp_create_project_params_bounds_and_export_errors() -> None:
    for kind in ("grinding", "pelletizing", "iron_ore"):
        resp = _call_tool("create_project", {"kind": kind})
        assert resp["result"]["isError"] is False
        assert resp["result"]["structuredContent"]["project"]["format_version"] == 1
        assert "validation_notice" in resp["result"]["structuredContent"]

    bad_kind = _call_tool("create_project", {"kind": "invalido"})
    assert bad_kind["result"]["isError"] is True

    bad_eq = _call_tool("get_model_parameters", {"type_id": "inexistente.modelo"})
    assert bad_eq["result"]["isError"] is True

    # Bloqueio de OOM DoS via n_classes fora de 3..101 ou bool
    oom_hi = _call_tool(
        "get_model_parameters", {"type_id": "grinding.ball_mill_pbm", "n_classes": 50000}
    )
    assert oom_hi["result"]["isError"] is True
    oom_lo = _call_tool(
        "get_model_parameters", {"type_id": "grinding.ball_mill_pbm", "n_classes": 2}
    )
    assert oom_lo["result"]["isError"] is True
    oom_bool = _call_tool(
        "get_model_parameters", {"type_id": "grinding.ball_mill_pbm", "n_classes": True}
    )
    assert oom_bool["result"]["isError"] is True

    # target_apertures_um > 100 rejeitado
    csv_b64 = base64.b64encode(b"mm;pass\n1.0;90\n0.5;50\n0.1;10\n").decode("ascii")
    too_many_ap = _call_tool(
        "import_dataset",
        {
            "file_base64": csv_b64,
            "filename": "a.csv",
            "size_col": 1,
            "value_col": 2,
            "first_data_row": 2,
            "size_unit": "mm",
            "distribution_kind": "cumulative_passing_pct",
            "target_apertures_um": [float(1000 - i) for i in range(105)],
        },
    )
    assert too_many_ap["result"]["isError"] is True

    # Exportação xlsx válida e formato inválido
    proj = example_project().model_dump(mode="json")
    xlsx_resp = _call_tool("export_project_report", {"project": proj, "format": "xlsx"})
    assert xlsx_resp["result"]["isError"] is False
    assert xlsx_resp["result"]["structuredContent"]["size_bytes"] > 1000

    bad_fmt = _call_tool("export_project_report", {"project": proj, "format": "pdf"})
    assert bad_fmt["result"]["isError"] is True


def test_mcp_calibration_and_optimization_fast_and_bounds() -> None:
    from coreminer.equipment import load_equipment_types
    from coreminer.project import (
        FeedSpec,
        Measurement,
        PortRef,
        Project,
        SpeciesSpec,
        UnitSpec,
        simulate,
    )

    plitt_params = dict(load_equipment_types()["grinding.plitt_cyclone"].example_params(6))
    p_true = Project(
        name="cal_mcp",
        apertures_um=[1000.0, 500.0, 250.0, 125.0, 63.0],
        species=[SpeciesSpec(id="ore", density_t_m3=3.2)],
        units=[UnitSpec(id="cyc", type="grinding.plitt_cyclone", params=plitt_params)],
        connections=[],
        feeds=[
            FeedSpec(
                target=PortRef(unit="cyc", port="feed"),
                water_tph=200.0,
                solids_tph=[[15.0], [20.0], [25.0], [20.0], [12.0], [8.0]],
            )
        ],
    )
    r_true = simulate(p_true)
    uf = next(s for s in r_true.streams if s.source.port == "underflow")
    of = next(s for s in r_true.streams if s.source.port == "overflow")
    water_uf = uf.water_tph / (uf.water_tph + of.water_tph)
    p_pert = p_true.model_copy(deep=True)
    p_pert.units[0].params.update(
        {"d50_factor": 1.25, "split_factor": 0.85, "sharpness_factor": 1.15}
    )
    p_pert.measurements = [
        Measurement(
            source=PortRef(unit="cyc", port="underflow"), passing_percent=uf.passing_percent or []
        )
    ]

    cal_resp = _call_tool(
        "run_calibration",
        {
            "project": p_pert.model_dump(mode="json"),
            "unit_id": "cyc",
            "water_to_underflow": water_uf,
            "pressure_kpa": r_true.unit_indicators["cyc"]["Pressão (kPa)"],
        },
    )
    assert cal_resp["result"]["isError"] is False
    assert (
        cal_resp["result"]["structuredContent"]["rms_after_percent"]
        <= (cal_resp["result"]["structuredContent"]["rms_before_percent"])
    )

    # Limites inválidos de calibração
    bad_w = _call_tool(
        "run_calibration",
        {"project": p_pert.model_dump(mode="json"), "unit_id": "cyc", "water_to_underflow": 1.2},
    )
    assert bad_w["result"]["isError"] is True
    bad_p = _call_tool(
        "run_calibration",
        {
            "project": p_pert.model_dump(mode="json"),
            "unit_id": "cyc",
            "water_to_underflow": 0.3,
            "pressure_kpa": -10.0,
        },
    )
    assert bad_p["result"]["isError"] is True

    # run_optimization em regime instantâneo (target_p80 > F80 -> no_grinding_needed)
    req_dict = {
        "apertures_um": [1000.0, 500.0, 250.0, 125.0, 63.0],
        "species": [{"id": "ore", "density_t_m3": 3.2}],
        "feed_solids_tph": [[1.0], [2.0], [5.0], [12.0], [30.0], [50.0]],
        "feed_solids_percent": 65.0,
        "bond_wi_kwh_t": {"value": 12.0, "origin": "D"},
        "target_p80_um": 900.0,
    }
    for fast_flag in (True, False):
        opt = _call_tool("run_optimization", {"request": req_dict, "fast": fast_flag})
        assert opt["result"]["isError"] is False
        assert opt["result"]["structuredContent"]["result"]["status"] == "no_grinding_needed"
        assert opt["result"]["structuredContent"]["fast_budget"] is fast_flag


def test_mcp_protocol_edge_cases_and_stdio_framing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import sys

    from coreminer.mcp_server import serve_stdio
    from coreminer.user_models import user_models_disabled

    # jsonrpc != "2.0" e method inválido -> -32600
    bad_ver = handle_jsonrpc_message({"jsonrpc": "1.0", "id": 1, "method": "ping"})
    assert bad_ver is not None
    assert bad_ver["error"]["code"] == -32600
    bad_method_type = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 2, "method": 123})
    assert bad_method_type is not None
    assert bad_method_type["error"]["code"] == -32600

    # tools/call omitindo arguments -> default {}
    no_args = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "list_equipment_models"},
        }
    )
    assert no_args is not None
    assert no_args["result"]["isError"] is False

    # tools/call com arguments não-dict -> -32602
    bad_args = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 4,
            "method": "tools/call",
            "params": {"name": "list_equipment_models", "arguments": ["bad"]},
        }
    )
    assert bad_args is not None
    assert bad_args["error"]["code"] == -32602

    # Método desconhecido -> -32601
    unknown_method = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 5, "method": "resources/list"})
    assert unknown_method is not None
    assert unknown_method["error"]["code"] == -32601

    # serve_stdio com múltiplos frames + caractere não-ASCII (ensure_ascii=True seguro no Windows)
    csv_file = tmp_path / "stdio_test.csv"
    csv_file.write_text("Malha (mm);Passante (%)\n1,0;95,0\n0,5;60,0\n0,1;15,0\n", encoding="utf-8")
    stdin_payload = "\n".join(
        [
            "",
            "{json quebrado",
            "[1, 2]",
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 40,
                    "method": "tools/call",
                    "params": {
                        "name": "inspect_dataset",
                        "arguments": {"file_path": str(csv_file)},
                    },
                }
            ),
            "",
        ]
    )
    out = io.StringIO()
    monkeypatch.setattr(sys, "stdin", io.StringIO(stdin_payload))
    monkeypatch.setattr(sys, "stdout", out)
    serve_stdio()

    lines = [line for line in out.getvalue().splitlines() if line.strip()]
    assert len(lines) == 3
    assert json.loads(lines[0])["error"]["code"] == -32700
    assert json.loads(lines[1])["error"]["code"] == -32600
    last = json.loads(lines[2])
    assert last["id"] == 40
    assert last["result"]["isError"] is False
    # Confirma ASCII puro na serialização stdio (imune a cp1252 no Windows)
    assert lines[2].isascii()
    assert user_models_disabled() is False


def test_mcp_real_subprocess_stdio_and_concurrency() -> None:
    import subprocess
    import sys
    from concurrent.futures import ThreadPoolExecutor

    # 1. Cliente independente real via subprocesso OS pipe (`python -m coreminer.cli mcp`)
    msgs = (
        "\n".join(
            [
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
                json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}),
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 3,
                        "method": "tools/call",
                        "params": {
                            "name": "run_simulation",
                            "arguments": {"project": example_project().model_dump(mode="json")},
                        },
                    }
                ),
            ]
        )
        + "\n"
    )
    proc = subprocess.run(
        [sys.executable, "-m", "coreminer.cli", "mcp"],
        input=msgs,
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    responses = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    assert len(responses) == 3
    assert responses[0]["result"]["protocolVersion"] == "2025-03-26"
    assert len(responses[1]["result"]["tools"]) == len(TOOL_SPECS)
    assert responses[2]["result"]["isError"] is False
    assert responses[2]["result"]["structuredContent"]["result"]["iterations"] == 12

    # 2. Concorrência: 8 chamadas paralelas sem vazamento de ContextVar
    def _worker(i: int) -> bool:
        r = handle_jsonrpc_message(
            {
                "jsonrpc": "2.0",
                "id": i,
                "method": "tools/call",
                "params": {"name": "list_equipment_models", "arguments": {}},
            },
            allow_file_path=(i % 2 == 0),
        )
        return r is not None and r["result"]["isError"] is False

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(_worker, range(8)))
    assert all(results)
