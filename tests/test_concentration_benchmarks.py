"""Benchmarks SINTÉTICOS da síntese de concentração (CCDS Etapa 2, Task 8).

Tudo aqui é hipótese, origem D (modelos de exemplo, nada validado em planta). O caso "a" é
só de teor (Fe e SiO2 reais do pedido, P80 relaxado a 105 µm, o que o moinho de exemplo
alcança); o P80 real de 45 µm é registrado em "f" sem afrouxar nada.
"""

from collections.abc import Iterator
from typing import Any

import pytest

from coreminer.design import synthesize
from coreminer.design.circuit import grinding_project
from coreminer.design.concentration_schema import (
    Alternative,
    ConcentrationRequest,
    ConcentrationResult,
    RejectedCandidate,
)
from coreminer.design.metrics import iron_balance_error_tph, product_metrics
from coreminer.design.optimize import residual_limit_tph
from coreminer.design.schema import DesignResult
from coreminer.design.synthesize import grinding_request, synthesize_circuit
from coreminer.design.topology import Rules, generate_topologies, product_port
from coreminer.project import Project, simulate
from design_fixtures import itabirito_request

TOPOLOGIES = {t.id: t for t in generate_topologies(Rules())}
RELAXED = {"min_fe_percent": 55.0, "max_sio2_percent": 8.0, "product_p80_um": 105.0}
GRADE_ONLY = {"product_p80_um": 105.0}  # Fe 67 % e SiO2 1,5 % reais, P80 do moinho de exemplo
POPSIZE, MAXITER = 4, 3  # moagem da Etapa 1 barata (origem D)
CHEAPEST = {
    "allowed_technologies": ["flotation"],
    "max_flotation_stages": 1,
    "max_scavengers": 0,
    "evaluations_per_candidate": 10,
}
FEED_PULP_TPH = 500.0 * 100 / 60.0


def _check_alternative(alt: Alternative) -> None:
    """Converge, Fe conservado, massa e água dentro da tolerância relativa; Fe e SiO2 válidos."""
    result = simulate(alt.project)
    tol = residual_limit_tph(FEED_PULP_TPH)
    assert result.global_residual_tph <= tol
    assert iron_balance_error_tph(alt.project, result) <= tol
    water_in = sum(s.water_tph for s in result.feeds)
    water_out = sum(s.water_tph for s in result.streams if s.is_product)
    assert water_out == pytest.approx(water_in, rel=1e-6)


def _reopens_equal(alt: Alternative) -> None:
    project = Project.model_validate_json(alt.project.model_dump_json())
    again = product_metrics(project, simulate(project), product_port(TOPOLOGIES[alt.topology_id]))
    for field in ("fe_grade_percent", "sio2_grade_percent", "fe_recovery_percent"):
        assert getattr(again, field) == pytest.approx(getattr(alt.metrics, field), rel=1e-9)


# ---- caminho barato (rápido): moagem fixa da Task 6 e só flotação com rougher ----------------


@pytest.fixture(scope="module")
def fast_result() -> Iterator[tuple[ConcentrationRequest, ConcentrationResult]]:
    request = itabirito_request(**RELAXED, **CHEAPEST)
    project = grinding_project(grinding_request(request), 6000.0, 100.0, 300.0)
    fixed = DesignResult(status="ok", project=project)
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(synthesize, "design_grinding", lambda *a, **k: fixed)
        yield request, synthesize_circuit(request)


def test_relaxed_spec_cheapest_path_has_a_feasible_alternative(
    fast_result: tuple[ConcentrationRequest, ConcentrationResult],
) -> None:
    _, result = fast_result
    assert result.status == "ok", result.diagnosis
    assert len(result.alternatives) >= 1
    for alt in result.alternatives:
        assert alt.metrics.fe_grade_percent >= 55.0
        assert alt.metrics.sio2_grade_percent <= 8.0
        _check_alternative(alt)


def test_exported_alternative_reopens_and_simulates_equal_in_core(
    fast_result: tuple[ConcentrationRequest, ConcentrationResult],
) -> None:
    _, result = fast_result
    for alt in result.alternatives:
        _reopens_equal(alt)


def test_reproducible_two_runs_equal(
    fast_result: tuple[ConcentrationRequest, ConcentrationResult],
) -> None:
    request, first = fast_result
    project = first.grinding.project if first.grinding else None
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(
            synthesize,
            "design_grinding",
            lambda *a, **k: DesignResult(status="ok", project=project),
        )
        second = synthesize_circuit(request)
    assert second.model_dump_json() == first.model_dump_json()


def _forbid(*_: Any, **__: Any) -> Any:
    raise AssertionError("não deveria simular nem avaliar")


def test_fe_70_is_rejected_early_without_simulation(monkeypatch: pytest.MonkeyPatch) -> None:
    # Hematita pura tem 69,9 % Fe: 70 % é fisicamente impossível.
    monkeypatch.setattr(synthesize, "design_grinding", _forbid)
    monkeypatch.setattr(synthesize, "evaluate_candidate", _forbid)
    result = synthesize_circuit(itabirito_request(min_fe_percent=70.0))
    assert result.status == "infeasible_request"
    assert result.alternatives == []
    assert result.rejected == []
    assert result.diagnosis


# ---- pesados (slow): enumeração completa das topologias --------------------------------------


@pytest.fixture(scope="module")
def grade_only() -> ConcentrationResult:
    request = itabirito_request(**GRADE_ONLY, evaluations_per_candidate=10, max_candidates=200)
    return synthesize_circuit(request, popsize=POPSIZE, maxiter=MAXITER)


@pytest.mark.slow
def test_a_full_itabirito_grade_only_every_candidate_is_simulated_or_rejected(
    grade_only: ConcentrationResult,
) -> None:
    r = grade_only
    assert r.stopped_by is None
    assert r.search["n_topologies"] == len(TOPOLOGIES)
    assert r.search["n_evaluated"] >= 8
    assert len(r.alternatives) + len(r.rejected) == r.search["n_evaluated"]
    assert all(isinstance(x, RejectedCandidate) and x.reason for x in r.rejected)
    for alt in r.alternatives:
        assert alt.metrics.fe_grade_percent >= 67.0
        assert alt.metrics.sio2_grade_percent <= 1.5
        _check_alternative(alt)
        _reopens_equal(alt)


@pytest.mark.slow
def test_b_relaxed_spec_full_enumeration_has_feasible_alternatives() -> None:
    request = itabirito_request(**RELAXED, evaluations_per_candidate=10, max_candidates=200)
    result = synthesize_circuit(request, popsize=POPSIZE, maxiter=MAXITER)
    assert result.status == "ok", result.diagnosis
    assert len(result.alternatives) >= 1
    print(
        f"\nRELAXED: avaliados {result.search['n_evaluated']}, viáveis "
        f"{len(result.alternatives)}, rejeitados {len(result.rejected)}"
    )


@pytest.mark.slow
def test_f_real_request_records_p80_45_not_reachable_and_grade_at_p80_105(
    grade_only: ConcentrationResult, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Pedido real (67 % Fe, 1,5 % SiO2, P80 45 µm), nada afrouxado: a moagem de exemplo não chega.
    monkeypatch.setattr(synthesize, "evaluate_candidate", _forbid)
    real = synthesize_circuit(itabirito_request(), popsize=POPSIZE, maxiter=MAXITER)
    assert real.status == "no_feasible"
    assert real.alternatives == []
    assert real.rejected == []
    assert real.grinding is not None
    assert real.grinding.status == "infeasible"
    assert "P80 do produto de 45 µm" in real.diagnosis[0]
    assert any("melhor P80" in line for line in real.diagnosis)
    print("\nPEDIDO REAL:", *real.diagnosis, sep="\n  ")

    # Mesmo teor com P80 105 µm: registra quantas topologias chegam e o melhor resultado.
    r = grade_only
    best = max(r.alternatives, key=lambda a: a.metrics.fe_recovery_percent, default=None)
    print(
        f"\n67/1,5 @ P80 105: avaliados {r.search['n_evaluated']}, viáveis {len(r.alternatives)}, "
        f"rejeitados {len(r.rejected)}"
    )
    if best:
        m = best.metrics
        print(
            f"melhor {best.topology_id}: Fe {m.fe_grade_percent:.2f} %, SiO2 "
            f"{m.sio2_grade_percent:.2f} %, recuperação {m.fe_recovery_percent:.1f} %"
        )
