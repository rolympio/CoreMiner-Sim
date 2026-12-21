from typing import Any

import pytest
from fastapi.testclient import TestClient

import coreminer.api as api
from coreminer.api import app
from coreminer.design import synthesize
from coreminer.design.circuit import grinding_project
from coreminer.design.metrics import product_metrics
from coreminer.design.optimize import residual_limit_tph
from coreminer.design.schema import DesignResult
from coreminer.design.synthesize import grinding_request
from coreminer.design.topology import Rules, generate_topologies, product_port
from coreminer.project import Project, SimulationResult
from design_fixtures import itabirito_request, wide_grid_body

client = TestClient(app, base_url="http://127.0.0.1")

TOPOLOGIES = {t.id: t for t in generate_topologies(Rules())}
# Pedido relaxado e o mais barato possível (só flotação, um estágio): como nos benchmarks.
CHEAP: dict[str, Any] = {
    "min_fe_percent": 55.0,
    "max_sio2_percent": 8.0,
    "product_p80_um": 105.0,
    "allowed_technologies": ["flotation"],
    "max_flotation_stages": 1,
    "max_scavengers": 0,
    "evaluations_per_candidate": 10,
}


def _body(**changes: Any) -> dict[str, Any]:
    return itabirito_request(**(CHEAP | changes)).model_dump(mode="json")


@pytest.fixture
def fast_grinding(monkeypatch: pytest.MonkeyPatch) -> None:
    """Moagem fixa (sem a busca da Etapa 1), como em test_concentration_benchmarks."""
    project = grinding_project(grinding_request(itabirito_request(**CHEAP)), 6000.0, 100.0, 300.0)
    fixed = DesignResult(status="ok", project=project)
    monkeypatch.setattr(synthesize, "design_grinding", lambda *a, **k: fixed)


def test_concentration_endpoint_rejects_impossible_request_early_200() -> None:
    body = itabirito_request(min_fe_percent=70.0).model_dump(mode="json")
    response = client.post("/api/design/concentration", json=body)
    assert response.status_code == 200, response.text
    out = response.json()
    assert out["status"] == "infeasible_request"
    assert out["alternatives"] == []
    assert out["diagnosis"]
    assert all(isinstance(line, str) and line for line in out["diagnosis"])
    assert "Fe" in " ".join(out["diagnosis"])


def test_concentration_endpoint_invalid_payload_422() -> None:
    body = _body()
    body["species"] = body["species"][:1]
    response = client.post("/api/design/concentration", json=body)
    assert response.status_code == 422
    assert "detail" in response.json()


def test_response_has_memory_with_request_and_seed() -> None:
    body = itabirito_request(min_fe_percent=70.0, seed=7).model_dump(mode="json")
    out = client.post("/api/design/concentration", json=body).json()
    assert out["memory"]["status"] == "infeasible_request"
    assert out["memory"]["request"]["min_fe_percent"] == 70.0
    assert out["memory"]["search"]["seed"] == 7


@pytest.mark.usefixtures("fast_grinding")
def test_alternative_project_simulates_through_api() -> None:
    response = client.post("/api/design/concentration", json=_body())
    assert response.status_code == 200, response.text
    out = response.json()
    assert out["status"] == "ok", out["diagnosis"]
    alt = out["alternatives"][0]
    sim = client.post("/api/simulate", json=alt["project"])
    assert sim.status_code == 200, sim.text
    result = SimulationResult.model_validate(sim.json())
    assert result.global_residual_tph <= residual_limit_tph(500.0 * 100 / 60.0)
    again = product_metrics(
        Project.model_validate(alt["project"]), result, product_port(TOPOLOGIES[alt["topology_id"]])
    )
    assert again.fe_grade_percent == pytest.approx(alt["metrics"]["fe_grade_percent"], rel=1e-9)


@pytest.mark.usefixtures("fast_grinding")
def test_http_time_ceiling_is_applied_reported_and_does_not_mutate_request() -> None:
    request = itabirito_request(**CHEAP, time_budget_s=3600.0)
    out = api.run_concentration_design(request)
    assert request.time_budget_s == 3600.0  # o pedido do chamador não é alterado
    assert out.search["time_budget_s"] == api.HTTP_MAX_TIME_BUDGET_S == 300.0
    assert out.search["http_time_budget_requested_s"] == 3600.0
    assert any("Teto de tempo do servidor HTTP" in line for line in out.experimental)
    assert out.memory["request"]["time_budget_s"] == 300.0
    assert out.memory["http_time_cap"] == {"requested_s": 3600.0, "applied_s": 300.0}


@pytest.mark.usefixtures("fast_grinding")
def test_http_time_ceiling_silent_when_request_is_within_it() -> None:
    out = api.run_concentration_design(itabirito_request(**CHEAP, time_budget_s=120.0))
    assert out.search["time_budget_s"] == 120.0
    assert "http_time_cap" not in out.memory
    assert not any("Teto de tempo do servidor" in line for line in out.experimental)


@pytest.mark.usefixtures("fast_grinding")
def test_http_evaluations_ceiling_is_applied_reported_and_does_not_mutate_request() -> None:
    request = itabirito_request(**(CHEAP | {"evaluations_per_candidate": 2000}))
    out = api.run_concentration_design(request)
    assert request.evaluations_per_candidate == 2000  # o pedido do chamador não é alterado
    assert out.search["evaluations_per_candidate"] == api.HTTP_MAX_EVALUATIONS_PER_CANDIDATE == 100
    assert out.search["http_evaluations_requested"] == 2000
    assert any("avaliações por candidato" in line for line in out.experimental)
    assert out.memory["request"]["evaluations_per_candidate"] == 100
    assert out.memory["http_evaluations_cap"] == {"requested": 2000, "applied": 100}


@pytest.mark.usefixtures("fast_grinding")
def test_http_evaluations_ceiling_silent_when_request_is_within_it() -> None:
    out = api.run_concentration_design(itabirito_request(**CHEAP))
    assert out.search["evaluations_per_candidate"] == 10
    assert "http_evaluations_cap" not in out.memory
    assert not any("avaliações por candidato" in line for line in out.experimental)


def test_http_accepts_20_apertures_and_rejects_21() -> None:
    ok = client.post("/api/design/concentration", json=wide_grid_body(20))
    assert ok.status_code == 200, ok.text
    assert ok.json()["status"] == "infeasible_request"  # rejeição precoce: instantânea
    bad = client.post("/api/design/concentration", json=wide_grid_body(21))
    assert bad.status_code == 422
    assert "no máximo 20 aberturas" in bad.text


def _fake_clock_synthesize(monkeypatch: pytest.MonkeyPatch, module: Any, step: float) -> None:
    """Relógio falso: cada leitura avança `step` s (início 0, uma conferência por candidato)."""
    real = module.synthesize_circuit
    ticks = iter(range(0, 10_000_000, int(step)))
    monkeypatch.setattr(
        module, "synthesize_circuit", lambda r, **k: real(r, now=lambda: next(ticks), **k)
    )


@pytest.mark.usefixtures("fast_grinding")
def test_http_time_cut_end_to_end(monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_clock_synthesize(monkeypatch, api, 200.0)  # teto aplicado de 300 s: 1 candidato e corta
    body = _body(time_budget_s=900.0, max_scavengers=1)  # >= 2 topologias
    before = dict(body)
    out = client.post("/api/design/concentration", json=body).json()
    assert body == before  # o pedido do chamador não é alterado
    assert out["stopped_by"] == "time"
    assert out["search"]["n_evaluated"] == 1
    assert any(
        "teto de tempo" in line and "não é reproduzível" in line for line in out["diagnosis"]
    )
    assert out["memory"]["http_time_cap"] == {"requested_s": 900.0, "applied_s": 300.0}
    assert out["memory"]["search"]["stopped_by"] == "time"
    assert out["memory"]["search"]["time_budget_s"] == 300.0
