"""Avaliação e otimização de um candidato de concentração (CCDS Etapa 2, Task 6)."""

from typing import Any

import pytest

from coreminer.design import evaluate
from coreminer.design.circuit import grinding_project
from coreminer.design.concentration_schema import (
    Alternative,
    ConcentrationRequest,
    RejectedCandidate,
)
from coreminer.design.evaluate import P80_ALLOWANCE, evaluate_candidate
from coreminer.design.metrics import iron_balance_error_tph, product_metrics
from coreminer.design.optimize import residual_limit_tph
from coreminer.design.schema import DesignRequest
from coreminer.design.topology import Rules, Topology, generate_topologies, product_port
from coreminer.project import PortRef, Project, simulate
from coreminer.solver.fixed_point import ConvergenceError
from design_fixtures import itabirito_request

TOPOLOGIES = {t.id: t for t in generate_topologies(Rules())}
# Regressão (exploração das 47 topologias no relatório da Task 6): flotação reversa só com
# rougher atinge, com os modelos de exemplo, a especificação relaxada abaixo.
ROUGHER = TOPOLOGIES["4ec6fdd7"]
RELAXED = {"min_fe_percent": 55.0, "max_sio2_percent": 8.0, "product_p80_um": 105.0}
BUDGET = 20
PRIMARY_KW = 6000.0


def relaxed(**over: Any) -> ConcentrationRequest:
    return itabirito_request(**(RELAXED | over))


@pytest.fixture(scope="module")
def grinding() -> Project:
    r = itabirito_request()
    request = DesignRequest(
        apertures_um=r.apertures_um,
        species=r.species,
        feed_solids_tph=r.feed_solids_tph,
        feed_solids_percent=r.feed_solids_percent,
        bond_wi_kwh_t=r.bond_wi_kwh_t,
        target_p80_um=r.product_p80_um,
    )
    # 6000 kW e corte 100 µm para 500 t/h (12 kWh/t): overflow com P80 ~103 µm.
    return grinding_project(request, PRIMARY_KW, 100.0, 300.0)


@pytest.fixture(scope="module")
def flows(grinding: Project) -> tuple[float, float]:
    out = next(
        s
        for s in simulate(grinding).streams
        if s.source == PortRef(unit="ciclone", port="overflow")
    )
    return out.solids_tph, out.water_tph


@pytest.fixture(scope="module")
def alternative(grinding: Project, flows: tuple[float, float]) -> Alternative:
    result = evaluate_candidate(
        ROUGHER, grinding, relaxed(), seed=0, budget=BUDGET, entry_flows=flows
    )
    assert isinstance(result, Alternative), result
    return result


def test_candidate_meeting_relaxed_spec_is_returned_as_alternative(
    alternative: Alternative,
) -> None:
    m = alternative.metrics
    assert alternative.topology_id == ROUGHER.id
    assert m.fe_grade_percent >= 55.0
    assert m.sio2_grade_percent <= 8.0
    assert m.p80_um is not None
    assert m.p80_um <= 105.0 * (1 + P80_ALLOWANCE)
    assert m.comminution_energy_kwh_t == pytest.approx(PRIMARY_KW / 500.0, rel=1e-6)
    assert set(alternative.design_variables) == {"rougher.residence_min", "rougher.cells"}
    assert alternative.missing_data == []
    assert any("origem D" in note for note in alternative.experimental)


def test_unreachable_spec_gives_rejected_with_best_values(
    grinding: Project, flows: tuple[float, float]
) -> None:
    # Só deslamagem: corta por tamanho, e as duas espécies têm a mesma granulometria na
    # alimentação, então o teor fica no da alimentação (41,94% Fe).
    deslime = TOPOLOGIES["c77087bf"]
    result = evaluate_candidate(deslime, grinding, relaxed(), seed=0, budget=10, entry_flows=flows)
    assert isinstance(result, RejectedCandidate)
    assert result.reason_code == "spec_unreachable"
    best = result.best_values
    assert best["fe_grade_percent"] < 55.0
    assert f"Fe {best['fe_grade_percent']:.2f} %" in result.reason
    assert "≥ 55 %" in result.reason
    assert "≤ 8 %" in result.reason


def failing_simulate(every: int) -> Any:
    calls = [0]

    def fake(project: Project) -> Any:
        calls[0] += 1
        if calls[0] % every == 0:
            raise ConvergenceError("falha simulada")
        return simulate(project)

    return fake


def test_non_converging_points_are_skipped_not_raised(
    grinding: Project, flows: tuple[float, float], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(evaluate, "simulate", failing_simulate(2))
    result = evaluate_candidate(
        ROUGHER, grinding, relaxed(), seed=0, budget=BUDGET, entry_flows=flows
    )
    assert isinstance(result, Alternative | RejectedCandidate)


def test_all_points_failing_gives_rejected_with_reason(
    grinding: Project, flows: tuple[float, float], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(evaluate, "simulate", failing_simulate(1))
    result = evaluate_candidate(ROUGHER, grinding, relaxed(), seed=0, budget=10, entry_flows=flows)
    assert isinstance(result, RejectedCandidate)
    assert result.reason_code == "no_convergence"
    assert "falha simulada" in result.reason


def test_alternative_project_resimulates_to_reported_metrics(alternative: Alternative) -> None:
    again = product_metrics(
        alternative.project, simulate(alternative.project), product_port(ROUGHER)
    )
    m = alternative.metrics
    assert again.fe_grade_percent == pytest.approx(m.fe_grade_percent, rel=1e-9)
    assert again.fe_recovery_percent == pytest.approx(m.fe_recovery_percent, rel=1e-9)


def test_iron_is_conserved_and_balance_within_relative_tolerance(
    alternative: Alternative,
) -> None:
    project = alternative.project
    result = simulate(project)
    # Etapa 1: polpa nova = 500 t/h de sólidos a 60% (833 t/h); tolerância 1e-8 dela.
    tol = residual_limit_tph(500.0 * 100 / 60.0)
    assert result.global_residual_tph <= tol
    assert iron_balance_error_tph(project, result) <= tol


def test_deterministic_for_same_seed(
    grinding: Project, flows: tuple[float, float], alternative: Alternative
) -> None:
    again = evaluate_candidate(
        ROUGHER, grinding, relaxed(), seed=0, budget=BUDGET, entry_flows=flows
    )
    assert again == alternative


def test_integer_variables_are_integers_in_result(alternative: Alternative) -> None:
    cells = alternative.design_variables["rougher.cells"]
    assert cells == round(cells)
    cells_param = next(u for u in alternative.project.units if u.id == "rougher").params["cells"]
    assert cells_param == cells


@pytest.mark.parametrize(
    "method", ["differential_evolution", "direct", "shgo", "dual_annealing", "bayesian"]
)
def test_every_search_method_runs_at_tiny_budget(
    method: str, grinding: Project, flows: tuple[float, float]
) -> None:
    t: Topology = ROUGHER
    request = relaxed(search_method=method)
    result = evaluate_candidate(t, grinding, request, seed=1, budget=10, entry_flows=flows)
    assert isinstance(result, Alternative | RejectedCandidate)
