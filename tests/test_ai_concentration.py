"""Camada de IA da síntese de concentração (CCDS Etapa 2): MCP, CLI e API pública."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

import coreminer
import coreminer.mcp_server as mcp
from coreminer.cli import main as cli_main
from coreminer.design.schema import DesignResult
from coreminer.design.topology import rules_description
from coreminer.mcp_server import handle_jsonrpc_message
from design_fixtures import itabirito_request, wide_grid_body

# Fe 70 % acima da hematita (69,9 %): rejeição precoce, sem moagem nem simulação.
IMPOSSIBLE = itabirito_request(min_fe_percent=70.0).model_dump(mode="json")


def _call(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    resp = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments},
        }
    )
    assert resp is not None
    return resp


def test_tools_list_includes_synthesize_and_topology_rules() -> None:
    listed = handle_jsonrpc_message({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert listed is not None
    tools = {t["name"]: t for t in listed["result"]["tools"]}
    assert {"synthesize_circuit", "list_topology_rules"} <= set(tools)
    assert tools["list_topology_rules"]["annotations"]["readOnlyHint"] is True
    rules = _call("list_topology_rules", {})["result"]["structuredContent"]
    assert rules["rules"] == rules_description()
    assert rules["grammar_version"]


def test_synthesize_rejects_invalid_payload_with_error_not_exception() -> None:
    body = dict(IMPOSSIBLE, species=IMPOSSIBLE["species"][:1])
    for args in ({"request": body}, {"request": "x"}, {}, {"request": IMPOSSIBLE, "fast": "s"}):
        resp = _call("synthesize_circuit", args)
        assert resp["result"]["isError"] is True, args
        assert "error_type" in json.loads(resp["result"]["content"][0]["text"])


def test_synthesize_early_rejection_through_jsonrpc() -> None:
    resp = _call("synthesize_circuit", {"request": IMPOSSIBLE})
    out = resp["result"]["structuredContent"]
    assert resp["result"]["isError"] is False
    assert out["result"]["status"] == "infeasible_request"
    assert out["result"]["alternatives"] == []
    assert "Fe" in " ".join(out["result"]["diagnosis"])
    assert out["memory"]["status"] == "infeasible_request"
    assert out["validation_notice"] == mcp.VALIDATION_NOTICE
    assert out["fast_budget"] is True
    assert "rápido" in out["budget_notice"]
    # Avisos não se acumulam entre chamadas (listas do módulo não são alteradas).
    again = _call("synthesize_circuit", {"request": IMPOSSIBLE})["result"]["structuredContent"]
    assert again["result"]["experimental"].count(out["budget_notice"]) == 1


def test_synthesize_caps_time_and_candidates_on_server() -> None:
    request = dict(IMPOSSIBLE, time_budget_s=3600.0, max_candidates=200)
    args = {"request": request, "fast": False}  # sem o corte do modo rápido
    out = _call("synthesize_circuit", args)["result"]["structuredContent"]
    assert request["time_budget_s"] == 3600.0  # a cópia do chamador não é alterada
    search = out["result"]["search"]
    assert search["time_budget_s"] == mcp.MCP_MAX_TIME_BUDGET_S == 120.0
    assert search["max_candidates"] == mcp.MCP_MAX_CANDIDATES == 40
    assert out["memory"]["mcp_caps"] == {
        "time_budget_s": {"requested": 3600.0, "applied": 120.0},
        "max_candidates": {"requested": 200, "applied": 40},
    }
    assert sum("Teto do servidor MCP" in line for line in out["result"]["experimental"]) == 2
    # Argumentos de topo substituem o pedido e também passam pelos tetos.
    out = _call(
        "synthesize_circuit",
        {"request": IMPOSSIBLE, "time_budget_s": 30.0, "max_candidates": 5, "fast": False},
    )["result"]["structuredContent"]
    assert out["result"]["search"]["time_budget_s"] == 30.0
    assert out["result"]["search"]["max_candidates"] == 5
    assert "mcp_caps" not in out["memory"]


def test_synthesize_fast_and_standard_budgets(monkeypatch: pytest.MonkeyPatch) -> None:
    from coreminer.design import synthesize

    calls: list[tuple[int, int]] = []

    def fake(_req: Any, *, popsize: int, maxiter: int) -> DesignResult:
        calls.append((popsize, maxiter))
        return DesignResult(status="infeasible")

    monkeypatch.setattr(synthesize, "design_grinding", fake)
    body = itabirito_request(evaluations_per_candidate=200).model_dump(mode="json")
    fast = _call("synthesize_circuit", {"request": body})["result"]["structuredContent"]
    std = _call("synthesize_circuit", {"request": body, "fast": False})["result"][
        "structuredContent"
    ]
    assert calls == [(4, 3), (8, 25)]
    assert body["evaluations_per_candidate"] == 200  # a cópia do chamador não é alterada
    assert fast["result"]["search"]["evaluations_per_candidate"] == 10
    assert std["result"]["search"]["evaluations_per_candidate"] == 100
    assert mcp.MCP_MAX_EVALUATIONS_PER_CANDIDATE == 100
    evals = "evaluations_per_candidate"
    assert fast["memory"]["mcp_caps"][evals] == {"requested": 200, "applied": 10}
    assert std["memory"]["mcp_caps"][evals] == {"requested": 200, "applied": 100}
    for out in (fast, std):
        assert any(
            "Teto do servidor MCP" in line and evals in line
            for line in out["result"]["experimental"]
        )
    # Abaixo do teto, o modo padrão mantém o pedido e não informa teto.
    below = itabirito_request(evaluations_per_candidate=50).model_dump(mode="json")
    low = _call("synthesize_circuit", {"request": below, "fast": False})["result"][
        "structuredContent"
    ]
    assert low["result"]["search"]["evaluations_per_candidate"] == 50
    assert evals not in low["memory"]["mcp_caps"]
    assert fast["fast_budget"] is True
    assert std["fast_budget"] is False
    assert "padrão" in std["budget_notice"]


def test_run_optimization_default_uses_standard_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[int, int]] = []

    def fake(_req: Any, *, popsize: int, maxiter: int) -> DesignResult:
        calls.append((popsize, maxiter))
        return DesignResult(status="infeasible")

    monkeypatch.setattr(mcp, "design_grinding", fake)
    req = {
        "apertures_um": [1000.0, 500.0, 250.0, 125.0, 63.0],
        "species": [{"id": "ore", "density_t_m3": 3.2}],
        "feed_solids_tph": [[1.0], [2.0], [5.0], [12.0], [30.0], [50.0]],
        "feed_solids_percent": 65.0,
        "bond_wi_kwh_t": {"value": 12.0, "origin": "D"},
        "target_p80_um": 100.0,
    }
    std = _call("run_optimization", {"request": req})["result"]["structuredContent"]
    fast = _call("run_optimization", {"request": req, "fast": True})["result"]["structuredContent"]
    assert calls == [(8, 25), (5, 8)]
    assert std["fast_budget"] is False
    assert "padrão" in std["budget_notice"]
    assert fast["fast_budget"] is True
    assert "rápido" in fast["budget_notice"]


def test_cli_synthesize_prints_result_for_early_rejection(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    req = tmp_path / "pedido.json"
    req.write_text(json.dumps(IMPOSSIBLE), encoding="utf-8")
    out_file = tmp_path / "saida.json"
    assert cli_main(["synthesize", str(req), "--out", str(out_file)]) == 0
    text = capsys.readouterr().out
    assert "infeasible_request" in text
    assert "Fe" in text
    saved = json.loads(out_file.read_text(encoding="utf-8"))
    assert saved["result"]["status"] == "infeasible_request"
    assert saved["memory"]["status"] == "infeasible_request"

    bad = tmp_path / "ruim.json"
    bad.write_text(json.dumps(dict(IMPOSSIBLE, species=[])), encoding="utf-8")
    assert cli_main(["synthesize", str(bad)]) == 2


def test_synthesize_accepts_20_apertures_and_rejects_21_through_mcp_and_cli(
    tmp_path: Path,
) -> None:
    ok = _call("synthesize_circuit", {"request": wide_grid_body(20)})
    assert ok["result"]["isError"] is False
    assert ok["result"]["structuredContent"]["result"]["status"] == "infeasible_request"
    bad = _call("synthesize_circuit", {"request": wide_grid_body(21)})
    assert bad["result"]["isError"] is True
    assert "no máximo 20 aberturas" in bad["result"]["content"][0]["text"]
    big = tmp_path / "grande.json"
    big.write_text(json.dumps(wide_grid_body(21)), encoding="utf-8")
    assert cli_main(["synthesize", str(big)]) == 2


def test_public_api_exports() -> None:
    for name in ("ConcentrationRequest", "ConcentrationResult", "synthesize_circuit"):
        assert name in coreminer.__all__
    result = coreminer.synthesize_circuit(coreminer.ConcentrationRequest.model_validate(IMPOSSIBLE))
    assert isinstance(result, coreminer.ConcentrationResult)
    assert result.status == "infeasible_request"


def _fixed_grinding(monkeypatch: pytest.MonkeyPatch) -> None:
    from coreminer.design import synthesize
    from coreminer.design.circuit import grinding_project
    from coreminer.design.synthesize import grinding_request
    from test_api_concentration import CHEAP

    project = grinding_project(grinding_request(itabirito_request(**CHEAP)), 6000.0, 100.0, 300.0)
    fixed = DesignResult(status="ok", project=project)
    monkeypatch.setattr(synthesize, "design_grinding", lambda *a, **k: fixed)


def test_mcp_time_cut_end_to_end(monkeypatch: pytest.MonkeyPatch) -> None:
    from coreminer.design import synthesize
    from test_api_concentration import CHEAP

    _fixed_grinding(monkeypatch)
    ticks = iter(range(0, 10_000_000, 100))  # início 0; 1ª conferência 100 s < 120 s; 2ª corta
    real = synthesize.synthesize_circuit
    monkeypatch.setattr(
        mcp, "synthesize_circuit", lambda r, **k: real(r, now=lambda: next(ticks), **k)
    )
    body = itabirito_request(**(CHEAP | {"time_budget_s": 900.0, "max_scavengers": 1})).model_dump(
        mode="json"
    )
    before = dict(body)
    out = _call("synthesize_circuit", {"request": body})["result"]["structuredContent"]
    assert body == before
    assert out["result"]["stopped_by"] == "time"
    assert out["result"]["search"]["n_evaluated"] == 1
    assert any("não é reproduzível" in line for line in out["result"]["diagnosis"])
    assert out["memory"]["mcp_caps"]["time_budget_s"] == {"requested": 900.0, "applied": 120.0}
    assert out["memory"]["search"]["stopped_by"] == "time"
    assert "não é reproduzível" in out["budget_notice"]


def test_mcp_same_seed_twice_gives_same_ranking_and_memory(monkeypatch: pytest.MonkeyPatch) -> None:
    from test_api_concentration import CHEAP

    _fixed_grinding(monkeypatch)
    body = itabirito_request(**(CHEAP | {"seed": 3, "max_candidates": 2})).model_dump(mode="json")

    def run() -> dict[str, Any]:
        out = _call("synthesize_circuit", {"request": body})["result"]["structuredContent"]
        out.pop("elapsed_ms")
        out["memory"]["software"].pop("note", None)  # a nota do git depende do ambiente
        return dict(out)

    first, second = run(), run()
    assert first["result"]["alternatives"], "o teste precisa de ao menos uma alternativa"
    assert [a["topology_id"] for a in first["result"]["alternatives"]] == [
        a["topology_id"] for a in second["result"]["alternatives"]
    ]
    assert first == second
