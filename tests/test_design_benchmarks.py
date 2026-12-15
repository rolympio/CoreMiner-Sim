"""Benchmarks SINTÉTICOS da Etapa 1 do CCDS (critérios de aceitação 1 a 7 do spec).

Todos os casos são sintéticos: alimentação de 6 classes do example.py (100 t/h, F80 = 1000 µm
exatos), Wi 12 kWh/t informado com origem E (não medido), cinética de moinho de exemplo
(origem D). Nenhum é dado de planta; passar aqui não valida o modelo em operação real.

A busca usa o orçamento curto FAST (o padrão leva dezenas de segundos); o que precisa do
orçamento padrão fica em `@pytest.mark.slow` (rodar com `-m slow`).
"""

from functools import cache, partial
from math import sqrt
from typing import Any

import pytest
from fastapi.testclient import TestClient

import coreminer.api as api
from coreminer.design.completeness import PRELIMINARY, completeness_report
from coreminer.design.energy import bond_specific_energy_kwh_t, feed_f80_um
from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DataOrigin, DesignRequest, DesignResult, Sourced
from coreminer.project import PortRef, Project, SimulationResult, SpeciesSpec, simulate

FAST: dict[str, Any] = {"popsize": 5, "maxiter": 8}
TINY: dict[str, Any] = {"popsize": 2, "maxiter": 1}  # só onde o resultado não depende da busca
# Faixa de sanidade da energia frente a Bond (Task 5, origem D): ordem de grandeza, não validação.
BOND_BAND = (0.5, 2.0)


def _request(origin: DataOrigin = "E", **changes: Any) -> DesignRequest:
    fields: dict[str, Any] = {
        "apertures_um": [1000.0, 500.0, 250.0, 125.0, 63.0],
        "species": [SpeciesSpec(id="minério", density_t_m3=3.5)],
        "feed_solids_tph": [[20.0], [25.0], [20.0], [15.0], [12.0], [8.0]],
        "feed_solids_percent": 70.0,
        "bond_wi_kwh_t": Sourced(value=12.0, origin=origin),
        "target_p80_um": 150.0,
    }
    return DesignRequest(**(fields | changes))


@cache
def _designed() -> DesignResult:
    return design_grinding(_request(), **FAST)


def _ok_project(result: DesignResult) -> Project:
    assert result.status == "ok", result.diagnosis
    assert result.project is not None
    return result.project


def _overflow_p80(sim: SimulationResult) -> float | None:
    port = PortRef(unit="ciclone", port="overflow")
    return next(s.p80_um for s in sim.streams if s.source == port)


# Critério 1: moagem e classificação com P80 alvo.
def test_benchmark_1_target_p80_reached_by_solver() -> None:
    request = _request()
    result = _designed()
    p80 = _overflow_p80(simulate(_ok_project(result)))
    assert p80 is not None
    assert abs(p80 / request.target_p80_um - 1) <= request.p80_tolerance
    assert result.achieved_p80_um == pytest.approx(p80)
    assert result.mill is not None
    assert result.cyclones is not None


# Critério 2: Bond conferido à mão.
def test_benchmark_2_bond_hand_calculation() -> None:
    # Caso documentado em energy.py: W = 10·12·(1/√100 − 1/√10000) = 120·(0,1 − 0,01) = 10,8.
    assert bond_specific_energy_kwh_t(12.0, 10000.0, 100.0) == pytest.approx(10.8)
    # Caso do benchmark. F80: o passante em 1000 µm é 100 − 20 = 80% exatos, logo F80 = 1000.
    request = _request()
    assert feed_f80_um(request) == pytest.approx(1000.0)
    # 1/√150 = 0,0816497; 1/√1000 = 0,0316228; W = 120·0,0500269 = 6,00323 kWh/t.
    hand = 10 * 12.0 * (1 / sqrt(150.0) - 1 / sqrt(1000.0))
    assert hand == pytest.approx(6.00323, rel=1e-5)
    result = _designed()
    assert result.bond_check_kwh_t == pytest.approx(hand)
    # A energia do projeto vem do modelo HF (cinética de exemplo, independe do Wi); a razão
    # observada com FAST e semente 0 é ~1,77 (docs/CCDS_PROGRESS.md). Faixa não afrouxada.
    assert result.specific_energy_kwh_t is not None
    ratio = result.specific_energy_kwh_t / hand
    assert BOND_BAND[0] <= ratio <= BOND_BAND[1]


# Critério 3: inviabilidade com diagnóstico.
def test_benchmark_3_target_below_grid_rejected_early() -> None:
    result = design_grinding(_request(target_p80_um=5.0), **FAST)
    assert result.status == "infeasible"
    assert result.project is None
    assert any("malha de peneiras" in line for line in result.diagnosis)


def test_benchmark_3_power_limit_diagnosed() -> None:
    # Bond pede 600 kW (6,0 kWh/t × 100 t/h); o limite de 100 kW decide, qualquer que seja a busca.
    result = design_grinding(_request(max_mill_power_kw=100.0), **TINY)
    assert result.status == "infeasible"
    assert result.project is None
    assert any("potência máxima do moinho de 100 kW" in line for line in result.diagnosis)
    assert any("Bond estima 600 kW" in line for line in result.diagnosis)


# Critério 4: dados incompletos.
def test_benchmark_4_missing_wi_listed_and_result_preliminary() -> None:
    result = _designed()
    wi = [m for m in result.missing_data if "Bond" in m]
    assert len(wi) == 1
    assert "indispensável" in wi[0]
    assert "origem E" in wi[0]
    assert PRELIMINARY.format(origin="E") in result.experimental
    assert any("origem D" in text for text in result.experimental)


@pytest.mark.parametrize(
    ("origin", "need"),
    [("A", None), ("B", "desejável"), ("C", "desejável"), ("D", "indispensável")],
)
def test_benchmark_4_wi_origin_class(origin: DataOrigin, need: str | None) -> None:
    missing, assumed = completeness_report(_request(origin))
    wi = [m for m in missing if "Bond" in m]
    if need is None:
        assert not wi
    else:
        assert len(wi) == 1
        assert need in wi[0]
        assert f"origem {origin}" in wi[0]
    assert (PRELIMINARY.format(origin=origin) in assumed) is (origin in ("D", "E"))


# Critério 5: reprodutibilidade.
def test_benchmark_5_same_input_and_seed_same_result() -> None:
    assert design_grinding(_request(), **FAST) == _designed()


def _without_seed(result: DesignResult) -> dict[str, Any]:
    data = result.model_dump(exclude={"search"})
    data["search"] = {k: v for k, v in result.search.items() if k != "seed"}  # semente pedida
    return data


def test_benchmark_5_direct_ignores_seed() -> None:
    first = design_grinding(_request(search_method="direct", seed=0), **TINY)
    second = design_grinding(_request(search_method="direct", seed=9), **TINY)
    assert first.search["seed_used"] is False
    assert _without_seed(first) == _without_seed(second)


@pytest.mark.slow
def test_benchmark_5_direct_ignores_seed_full_design() -> None:
    first = design_grinding(_request(search_method="direct", seed=0), **FAST)
    second = design_grinding(_request(search_method="direct", seed=9), **FAST)
    assert first.status == "ok", first.diagnosis
    assert _without_seed(first) == _without_seed(second)


# Critério 6: conservação de massa e de água no projeto final.
def test_benchmark_6_mass_and_water_conserved() -> None:
    sim = simulate(_ok_project(_designed()))
    assert sim.global_residual_tph <= 1e-6
    water_in = sum(f.water_tph for f in sim.feeds)
    water_out = sum(s.water_tph for s in sim.streams if s.is_product)
    assert water_out == pytest.approx(water_in, rel=1e-6)


# Critério 7: o projeto exportado reabre e simula com o mesmo resultado.
def test_benchmark_7_exported_project_round_trips() -> None:
    result = _designed()
    project = _ok_project(result)
    reopened = Project.model_validate_json(project.model_dump_json())
    assert reopened == project
    assert _overflow_p80(simulate(reopened)) == pytest.approx(result.achieved_p80_um)


def test_benchmark_7_http_design_then_simulate(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(api, "design_grinding", partial(design_grinding, **FAST))
    client = TestClient(api.app, base_url="http://127.0.0.1")
    body = _request().model_dump(mode="json")
    design = client.post("/api/design/grinding", json=body)
    assert design.status_code == 200, design.text
    payload = design.json()
    assert payload["status"] == "ok", payload["diagnosis"]
    # Mesma entrada e semente pela API: mesmo projeto do núcleo.
    assert Project.model_validate(payload["project"]) == _ok_project(_designed())
    sim = client.post("/api/simulate", json=payload["project"])
    assert sim.status_code == 200, sim.text
    overflow = next(
        s for s in sim.json()["streams"] if s["source"] == {"unit": "ciclone", "port": "overflow"}
    )
    assert overflow["p80_um"] == pytest.approx(payload["achieved_p80_um"])
