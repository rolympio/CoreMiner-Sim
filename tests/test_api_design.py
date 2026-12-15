from functools import partial
from typing import Any

import pytest
from fastapi.testclient import TestClient

import coreminer.api as api
from coreminer.api import app
from coreminer.design import search
from coreminer.design.optimize import design_grinding

client = TestClient(app, base_url="http://127.0.0.1")

# Busca curta (o padrão do endpoint leva dezenas de segundos), como em test_design_optimize.
FAST: dict[str, Any] = {"popsize": 5, "maxiter": 8}


def _body(**changes: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "apertures_um": [1000.0, 500.0, 250.0, 125.0, 63.0],
        "species": [{"id": "minério", "density_t_m3": 3.5}],
        "feed_solids_tph": [[20.0], [25.0], [20.0], [15.0], [12.0], [8.0]],
        "feed_solids_percent": 70.0,
        "bond_wi_kwh_t": {"value": 12.0, "origin": "D"},
        "target_p80_um": 150.0,
    }
    return body | changes


@pytest.fixture
def fast_search(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api, "design_grinding", partial(design_grinding, **FAST))


@pytest.mark.usefixtures("fast_search")
def test_design_endpoint_returns_project_that_simulates() -> None:
    response = client.post("/api/design/grinding", json=_body())
    assert response.status_code == 200, response.text
    design = response.json()
    assert design["status"] == "ok", design["diagnosis"]
    sim = client.post("/api/simulate", json=design["project"])
    assert sim.status_code == 200, sim.text
    overflow = next(
        st
        for st in sim.json()["streams"]
        if st["source"] == {"unit": "ciclone", "port": "overflow"}
    )
    assert overflow["p80_um"] == pytest.approx(design["achieved_p80_um"])
    assert design["achieved_p80_um"] == pytest.approx(150.0, rel=0.05)
    assert design["memory"]["status"] == "ok"


@pytest.mark.parametrize(
    "changes",
    [{"target_p80_um": -5.0}, {"search_method": "magia"}],
)
def test_design_endpoint_rejects_invalid_request(changes: dict[str, Any]) -> None:
    response = client.post("/api/design/grinding", json=_body(**changes))
    assert response.status_code == 422
    assert "detail" in response.json()


def test_design_endpoint_rejects_too_many_apertures_in_portuguese() -> None:
    apertures = [1000.0 / 1.05**i for i in range(101)]
    body = _body(apertures_um=apertures, feed_solids_tph=[[1.0]] * 102)
    response = client.post("/api/design/grinding", json=body)
    assert response.status_code == 422
    assert "no máximo 100 aberturas" in response.text


def test_design_endpoint_reports_infeasible_with_diagnosis() -> None:
    # Pipeline real, sem patch: meta abaixo da menor abertura é recusada logo no início.
    response = client.post("/api/design/grinding", json=_body(target_p80_um=5.0))
    assert response.status_code == 200, response.text
    design = response.json()
    assert design["status"] == "infeasible"
    assert design["project"] is None
    assert design["diagnosis"]
    assert all(isinstance(line, str) and line for line in design["diagnosis"])


def test_design_endpoint_no_grinding_needed_with_real_pipeline() -> None:
    response = client.post("/api/design/grinding", json=_body(target_p80_um=1500.0))
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "no_grinding_needed"


def test_design_endpoint_memory_has_seed_method_and_tolerances() -> None:
    response = client.post(
        "/api/design/grinding",
        json=_body(target_p80_um=1500.0, seed=7, search_method="direct", p80_tolerance=0.03),
    )
    memory = response.json()["memory"]
    assert memory["tolerances"]["p80_relative"] == 0.03
    assert memory["optimizer"]["search_method"] == "direct"
    assert memory["solver"]["search"] == search.DESCRIPTIONS["direct"]
    assert memory["solver"]["search_seed"].startswith("ignorada")  # direct é determinístico
    stochastic = client.post("/api/design/grinding", json=_body(target_p80_um=1500.0, seed=7))
    assert stochastic.json()["memory"]["solver"]["search_seed"].startswith("7")


@pytest.mark.parametrize("limit", [None, 250.0])
def test_design_endpoint_circulating_load_limit_round_trips(limit: float | None) -> None:
    response = client.post(
        "/api/design/grinding",
        json=_body(target_p80_um=1500.0, max_circulating_load_percent=limit),
    )
    assert response.status_code == 200, response.text
    expected = 400.0 if limit is None else limit
    assert response.json()["memory"]["tolerances"]["max_circulating_load_percent"] == expected


def test_design_endpoint_memory_reproduces_request() -> None:
    from coreminer.design.schema import DesignRequest

    body = _body(target_p80_um=1500.0, max_mill_power_kw=900.0)
    memory = client.post("/api/design/grinding", json=body).json()["memory"]
    assert DesignRequest.model_validate(memory["request"]) == DesignRequest.model_validate(body)
    assert memory["request"]["max_circulating_load_percent"] is None


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"bond_wi_kwh_t": {"value": 1e308, "origin": "D"}}, "Bond Wi"),
        ({"feed_solids_tph": [[1e308], [1e308], [20.0], [15.0], [12.0], [8.0]]}, "Alimentação"),
        ({"seed": -1}, "seed"),
    ],
)
def test_extreme_inputs_rejected_without_running_search(
    monkeypatch: pytest.MonkeyPatch, changes: dict[str, Any], message: str
) -> None:
    def never(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("a busca não deveria rodar")

    monkeypatch.setattr(api, "design_grinding", never)
    response = client.post("/api/design/grinding", json=_body(**changes))
    assert response.status_code == 422
    assert message in response.text
