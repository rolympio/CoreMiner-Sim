"""Orquestrador da síntese de concentração (CCDS Etapa 2, Task 7)."""

from collections.abc import Callable, Iterator
from typing import Any

import pytest

from coreminer.design import evaluate, synthesize
from coreminer.design.circuit import grinding_project
from coreminer.design.concentration_memory import concentration_memory
from coreminer.design.concentration_schema import (
    Alternative,
    AlternativeMetrics,
    ConcentrationRequest,
    ConcentrationResult,
    RejectedCandidate,
)
from coreminer.design.metrics import product_metrics
from coreminer.design.schema import DesignResult
from coreminer.design.synthesize import grinding_request, synthesize_circuit
from coreminer.design.topology import Rules, Topology, generate_topologies, product_port
from coreminer.project import Project, simulate
from design_fixtures import itabirito_request

RELAXED = {"min_fe_percent": 55.0, "max_sio2_percent": 8.0, "product_p80_um": 105.0}
IDS = [t.id for t in generate_topologies(Rules())]
POPSIZE, MAXITER = 4, 3  # moagem da Etapa 1 barata nos testes (~12 s)


def relaxed(**over: Any) -> ConcentrationRequest:
    return itabirito_request(**(RELAXED | over))


@pytest.fixture(scope="module")
def fast_grinding() -> DesignResult:
    """Moagem fixa da Task 6 (6000 kW, corte 100 µm, P80 ~103 µm) como resultado da Etapa 1."""
    project = grinding_project(grinding_request(relaxed()), 6000.0, 100.0, 300.0)
    return DesignResult(status="ok", project=project)


@pytest.fixture
def patched_grinding(monkeypatch: pytest.MonkeyPatch, fast_grinding: DesignResult) -> None:
    monkeypatch.setattr(synthesize, "design_grinding", lambda *a, **k: fast_grinding)


def _forbid(*_: Any, **__: Any) -> Any:
    raise AssertionError("não deveria simular nem avaliar")


def _fake_evaluator(
    table: dict[str, tuple[float, float, float] | None], project: Project
) -> Callable[..., Alternative | RejectedCandidate]:
    """Avaliador por tabela: id -> (recuperação, teor de Fe, energia) ou None (rejeitado)."""

    def fake(t: Topology, *_: Any, **__: Any) -> Alternative | RejectedCandidate:
        row = table.get(t.id)
        if row is None:
            return RejectedCandidate(
                topology_id=t.id,
                description=t.description,
                reason_code="spec_unreachable",
                reason="tabela",
                best_values={
                    "fe_grade_percent": 50.0,
                    "sio2_grade_percent": 9.0,
                    "fe_recovery_percent": 70.0,
                },
            )
        rec, fe, energy = row
        metrics = AlternativeMetrics(
            fe_grade_percent=fe,
            sio2_grade_percent=5.0,
            fe_recovery_percent=rec,
            mass_recovery_percent=50.0,
            p80_um=100.0,
            comminution_energy_kwh_t=energy,
        )
        return Alternative(
            topology_id=t.id,
            description=t.description,
            project=project,
            metrics=metrics,
            design_variables={},
            active_constraints=[],
            missing_data=[],
        )

    return fake


def test_grinding_request_derives_from_concentration_request() -> None:
    r = relaxed(seed=7, search_method="direct")
    g = grinding_request(r)
    assert g.target_p80_um == r.product_p80_um
    assert g.feed_solids_tph == r.feed_solids_tph
    assert g.species == r.species
    assert g.bond_wi_kwh_t == r.bond_wi_kwh_t
    assert (g.seed, g.search_method) == (7, "direct")


def test_rejects_physically_impossible_request_before_any_simulation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for module, name in [
        (synthesize, "design_grinding"),
        (synthesize, "evaluate_candidate"),
        (evaluate, "simulate"),
    ]:
        monkeypatch.setattr(module, name, _forbid)
    request = itabirito_request(min_fe_percent=75.0)  # acima dos 69,9 % da hematita
    before = request.model_dump()
    result = synthesize_circuit(request)
    assert result.status == "infeasible_request"
    assert result.alternatives == []
    assert result.rejected == []
    assert result.grinding is None
    assert any("Fe mínimo" in line for line in result.diagnosis)
    assert request.model_dump() == before


def test_no_topology_allowed_gives_infeasible_request(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(synthesize, "design_grinding", _forbid)
    monkeypatch.setattr(synthesize, "evaluate_candidate", _forbid)
    result = synthesize_circuit(relaxed(allowed_technologies=[]))
    assert result.status == "infeasible_request"
    assert "nenhum circuito candidato" in result.diagnosis[0]
    assert result.search["n_topologies"] == 0


@pytest.mark.usefixtures("patched_grinding")
def test_ranking_order_and_pareto_subset(
    monkeypatch: pytest.MonkeyPatch, fast_grinding: DesignResult
) -> None:
    a, b, c, d, e, f = IDS[:6]
    table: dict[str, tuple[float, float, float] | None] = {
        a: (90.0, 60.0, 12.0),  # dominada por b
        b: (90.0, 62.0, 11.0),
        c: (95.0, 58.0, 13.0),
        d: (80.0, 70.0, 12.0),
        e: None,  # rejeitada
        f: (80.0, 70.0, 12.0),  # igual a d: desempate pelo id; iguais não se dominam
    }
    assert fast_grinding.project is not None
    monkeypatch.setattr(
        synthesize, "evaluate_candidate", _fake_evaluator(table, fast_grinding.project)
    )
    result = synthesize_circuit(relaxed(max_candidates=6))
    assert result.status == "ok"
    assert [x.topology_id for x in result.alternatives] == [c, b, a, *sorted([d, f])]
    assert set(result.pareto_ids) == {b, c, d, f}
    assert set(result.pareto_ids) <= {x.topology_id for x in result.alternatives}
    assert [r.topology_id for r in result.rejected] == [e]


@pytest.mark.usefixtures("patched_grinding")
def test_time_budget_stops_and_says_so(
    monkeypatch: pytest.MonkeyPatch, fast_grinding: DesignResult
) -> None:
    assert fast_grinding.project is not None
    monkeypatch.setattr(
        synthesize, "evaluate_candidate", _fake_evaluator({}, fast_grinding.project)
    )
    ticks: Iterator[float] = iter([0.0, 1.0, 5.0, 10.0, 99.0])  # início, depois 1 por candidato
    result = synthesize_circuit(relaxed(time_budget_s=10.0), now=lambda: next(ticks))
    assert result.stopped_by == "time"
    assert result.search["n_evaluated"] == 2
    assert result.status == "no_feasible"
    assert any("teto de tempo" in line and "2 de 47" in line for line in result.diagnosis)
    assert any("não prova inviabilidade" in line for line in result.diagnosis)


@pytest.mark.usefixtures("patched_grinding")
def test_time_ceiling_before_any_candidate_says_only_cut(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(synthesize, "evaluate_candidate", _forbid)
    ticks: Iterator[float] = iter([0.0, 50.0])  # a moagem já gastou o teto
    result = synthesize_circuit(relaxed(time_budget_s=10.0), now=lambda: next(ticks))
    assert result.stopped_by == "time"
    assert result.search["n_evaluated"] == 0
    assert result.status == "no_feasible"
    assert len(result.diagnosis) == 1
    assert "teto de tempo" in result.diagnosis[0]
    assert "0 de 47" in result.diagnosis[0]
    assert not any("Nenhum dos" in line or "None" in line for line in result.diagnosis)


def test_feed_already_finer_than_product_is_not_called_infeasible_grinding(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fine = DesignResult(status="no_grinding_needed", specific_energy_kwh_t=0.0)
    monkeypatch.setattr(synthesize, "design_grinding", lambda *a, **k: fine)
    monkeypatch.setattr(synthesize, "evaluate_candidate", _forbid)
    result = synthesize_circuit(relaxed())
    assert result.status == "no_feasible"
    assert result.grinding == fine
    assert "já é mais fina" in result.diagnosis[0]
    assert not any("inviável" in line or "sem projeto" in line for line in result.diagnosis)


@pytest.mark.usefixtures("patched_grinding")
def test_max_candidates_caps_the_list_and_says_so(
    monkeypatch: pytest.MonkeyPatch, fast_grinding: DesignResult
) -> None:
    assert fast_grinding.project is not None
    calls: list[str] = []
    fake = _fake_evaluator({}, fast_grinding.project)

    def counting(t: Topology, *a: Any, **k: Any) -> Alternative | RejectedCandidate:
        calls.append(t.id)
        return fake(t, *a, **k)

    monkeypatch.setattr(synthesize, "evaluate_candidate", counting)
    result = synthesize_circuit(relaxed(max_candidates=3))
    assert calls == IDS[:3]  # ordem estável do gerador
    assert result.stopped_by == "max_candidates"
    assert any("teto de 3 candidatos" in line for line in result.diagnosis)
    # O melhor rejeitado aparece no diagnóstico de no_feasible.
    assert any("Nenhum dos 3 candidatos" in line for line in result.diagnosis)

    calls.clear()
    few = synthesize_circuit(
        relaxed(allowed_technologies=["flotation"], max_flotation_stages=1, max_candidates=5)
    )
    assert len(calls) == 2
    assert few.stopped_by is None


# Ponta a ponta: moagem pela Etapa 1 (barata) e avaliação real, só flotação com rougher.
E2E = {
    "allowed_technologies": ["flotation"],
    "max_flotation_stages": 1,
    "max_scavengers": 0,
    "evaluations_per_candidate": 10,
}


@pytest.mark.usefixtures("patched_grinding")
def test_fast_real_evaluation_is_deterministic_and_resimulates() -> None:
    """Caminho real (evaluate_candidate de verdade) sobre a moagem fixa, sem design_grinding."""
    request = relaxed(**E2E)
    first = synthesize_circuit(request)
    second = synthesize_circuit(request)
    assert first.search["n_evaluated"] == 1
    assert first.status == "ok", first.diagnosis
    assert second.model_dump_json() == first.model_dump_json()
    assert concentration_memory(request, second) == concentration_memory(request, first)
    topologies = {t.id: t for t in generate_topologies(Rules())}
    for alt in first.alternatives:
        project = Project.model_validate_json(alt.project.model_dump_json())
        port = product_port(topologies[alt.topology_id])
        again = product_metrics(project, simulate(project), port)
        for field in ("fe_grade_percent", "sio2_grade_percent", "fe_recovery_percent"):
            assert getattr(again, field) == pytest.approx(getattr(alt.metrics, field), rel=1e-9)


@pytest.fixture(scope="module")
def e2e() -> tuple[ConcentrationRequest, ConcentrationResult]:
    request = relaxed(**E2E)
    return request, synthesize_circuit(request, popsize=POPSIZE, maxiter=MAXITER)


@pytest.mark.slow
def test_end_to_end_relaxed_spec_returns_resimulable_alternative(
    e2e: tuple[ConcentrationRequest, ConcentrationResult],
) -> None:
    request, result = e2e
    assert request.model_dump() == relaxed(**E2E).model_dump()  # pedido intacto
    assert result.status == "ok", result.diagnosis
    assert result.grinding is not None
    assert result.grinding.status == "ok"
    assert result.alternatives[0].topology_id == "4ec6fdd7"
    assert result.pareto_ids == ["4ec6fdd7"]
    alt = result.alternatives[0]
    assert alt.metrics.comminution_energy_kwh_t == pytest.approx(
        result.grinding.specific_energy_kwh_t, rel=1e-6
    )
    topology = next(t for t in generate_topologies(Rules()) if t.id == alt.topology_id)
    again = product_metrics(alt.project, simulate(alt.project), product_port(topology))
    for field in ("fe_grade_percent", "sio2_grade_percent", "fe_recovery_percent"):
        assert getattr(again, field) == pytest.approx(getattr(alt.metrics, field), rel=1e-9)


@pytest.mark.slow
def test_same_request_same_seed_same_ranking(
    e2e: tuple[ConcentrationRequest, ConcentrationResult],
) -> None:
    request, first = e2e
    second = synthesize_circuit(request, popsize=POPSIZE, maxiter=MAXITER)
    assert second.model_dump() == first.model_dump()


@pytest.mark.slow
def test_result_serializes_and_alternative_projects_validate(
    e2e: tuple[ConcentrationRequest, ConcentrationResult],
) -> None:
    _, result = e2e
    assert ConcentrationResult.model_validate_json(result.model_dump_json()) == result
    for alt in result.alternatives:
        assert Project.model_validate(alt.project.model_dump(mode="json")) == alt.project


@pytest.mark.slow
def test_itabirito_p80_45_ends_no_feasible_with_grinding_diagnosis(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(synthesize, "evaluate_candidate", _forbid)
    result = synthesize_circuit(itabirito_request(), popsize=POPSIZE, maxiter=MAXITER)
    assert result.status == "no_feasible"
    assert result.grinding is not None
    assert result.grinding.status == "infeasible"
    assert result.alternatives == []
    assert result.rejected == []
    assert "P80 do produto de 45 µm" in result.diagnosis[0]
    assert any("9000 kW" in line and "melhor P80" in line for line in result.diagnosis)
