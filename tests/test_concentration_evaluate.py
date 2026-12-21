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
from coreminer.design.topology import Rules, generate_topologies, product_port
from coreminer.project import PortRef, Project, SimulationResult, simulate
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


class Spy:
    """`simulate` contado; falha (ConvergenceError) a cada `every` chamadas, se pedido."""

    def __init__(self, every: int = 0) -> None:
        self.every, self.calls, self.raised = every, 0, 0

    def __call__(self, project: Project) -> SimulationResult:
        self.calls += 1
        if self.every and self.calls % self.every == 0:
            self.raised += 1
            raise ConvergenceError("falha simulada")
        return simulate(project)


def test_non_converging_points_are_skipped_not_raised(
    grinding: Project, flows: tuple[float, float], monkeypatch: pytest.MonkeyPatch
) -> None:
    spy = Spy(every=2)
    monkeypatch.setattr(evaluate, "simulate", spy)
    result = evaluate_candidate(
        ROUGHER, grinding, relaxed(), seed=0, budget=BUDGET, entry_flows=flows
    )
    # Metade dos pontos falhou e foi pulada; os outros bastaram para achar a alternativa.
    assert spy.raised >= BUDGET // 2 - 1
    assert spy.calls > spy.raised
    assert isinstance(result, Alternative)
    assert result.metrics.fe_grade_percent >= 55.0


def test_all_points_failing_gives_rejected_with_reason(
    grinding: Project, flows: tuple[float, float], monkeypatch: pytest.MonkeyPatch
) -> None:
    spy = Spy(every=1)
    monkeypatch.setattr(evaluate, "simulate", spy)
    result = evaluate_candidate(ROUGHER, grinding, relaxed(), seed=0, budget=10, entry_flows=flows)
    assert isinstance(result, RejectedCandidate)
    assert result.reason_code == "no_convergence"
    assert "falha simulada" in result.reason
    assert spy.calls == spy.raised >= 5  # todo ponto avaliado falhou, nenhum escapou
    assert f"Nenhum dos {spy.calls} pontos" in result.reason


def test_real_spec_on_rougher_is_rejected_for_p80_only(
    grinding: Project, flows: tuple[float, float]
) -> None:
    # Espec. real (67 % Fe, 1,5 % SiO2, P80 45 µm): teor atingível, P80 da moagem ~103 µm.
    result = evaluate_candidate(
        ROUGHER, grinding, itabirito_request(), seed=0, budget=BUDGET, entry_flows=flows
    )
    assert isinstance(result, RejectedCandidate)
    assert result.reason_code == "p80_not_met"
    best = result.best_values
    assert best["fe_grade_percent"] >= 67.0
    assert best["sio2_grade_percent"] <= 1.5
    for text in (
        f"Fe {best['fe_grade_percent']:.2f} %",
        f"SiO2 {best['sio2_grade_percent']:.2f} %",
        f"recuperação de Fe {best['fe_recovery_percent']:.1f} %",
        f"P80 {best['p80_um']:.1f} µm",
        "limite 45.9 µm",
    ):
        assert text in result.reason


def with_residual(value: float) -> Any:
    def fake(project: Project) -> SimulationResult:
        return simulate(project).model_copy(update={"global_residual_tph": value})

    return fake


@pytest.mark.parametrize(
    ("patch", "value", "text"),
    [
        ("simulate", 1.0, "resíduo de massa"),
        ("iron_balance_error_tph", 1.0, "balanço de Fe"),
    ],
)
def test_balance_failures_give_iron_not_conserved(
    patch: str,
    value: float,
    text: str,
    grinding: Project,
    flows: tuple[float, float],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fake = with_residual(value) if patch == "simulate" else (lambda *_: value)
    monkeypatch.setattr(evaluate, patch, fake)
    result = evaluate_candidate(ROUGHER, grinding, relaxed(), seed=0, budget=10, entry_flows=flows)
    assert isinstance(result, RejectedCandidate)
    assert result.reason_code == "iron_not_conserved"
    assert text in result.reason
    assert "8.3e-06 t/h" in result.reason  # a tolerância aparece no motivo


@pytest.mark.parametrize("patch", ["simulate", "iron_balance_error_tph"])
def test_nan_balance_is_never_an_alternative(
    patch: str, grinding: Project, flows: tuple[float, float], monkeypatch: pytest.MonkeyPatch
) -> None:
    nan = float("nan")
    fake = with_residual(nan) if patch == "simulate" else (lambda *_: nan)
    monkeypatch.setattr(evaluate, patch, fake)
    result = evaluate_candidate(ROUGHER, grinding, relaxed(), seed=0, budget=10, entry_flows=flows)
    assert isinstance(result, RejectedCandidate)
    assert result.reason_code == "iron_not_conserved"


def test_unmet_min_recovery_is_spec_unreachable_citing_target(
    grinding: Project, flows: tuple[float, float]
) -> None:
    request = relaxed(min_fe_recovery_percent=99.9)
    result = evaluate_candidate(ROUGHER, grinding, request, seed=0, budget=10, entry_flows=flows)
    assert isinstance(result, RejectedCandidate)
    assert result.reason_code == "spec_unreachable"
    assert result.best_values["fe_recovery_percent"] < 99.9
    assert "alvo ≥ 99.9 %" in result.reason


def test_feasible_point_failing_reconfirmation_is_not_labelled_p80(
    grinding: Project, flows: tuple[float, float], monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: set[str] = set()

    def once(project: Project) -> SimulationResult:  # cada projeto só simula uma vez
        key = project.model_dump_json()
        if key in seen:
            raise ConvergenceError("falha na reconfirmação")
        seen.add(key)
        return simulate(project)

    monkeypatch.setattr(evaluate, "simulate", once)
    result = evaluate_candidate(ROUGHER, grinding, relaxed(), seed=0, budget=10, entry_flows=flows)
    assert isinstance(result, RejectedCandidate)
    assert result.reason_code == "no_convergence"
    assert "reconfirma" in result.reason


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
    method: str, grinding: Project, flows: tuple[float, float], monkeypatch: pytest.MonkeyPatch
) -> None:
    spy = Spy()
    monkeypatch.setattr(evaluate, "simulate", spy)
    request = relaxed(search_method=method)
    result = evaluate_candidate(ROUGHER, grinding, request, seed=1, budget=10, entry_flows=flows)
    assert isinstance(result, Alternative | RejectedCandidate)
    # Busca de fato rodou, dentro do orçamento (10) mais a reconfirmação do escolhido.
    assert 1 <= spy.calls <= 11


def test_regrind_energy_is_primary_plus_regrind_kw_over_fresh_solids(
    grinding: Project, flows: tuple[float, float]
) -> None:
    topology = TOPOLOGIES["ed05e59f"]  # rougher + 1 scavenger + 1 remoagem
    request = relaxed()
    result = evaluate_candidate(topology, grinding, request, seed=0, budget=10, entry_flows=flows)
    assert isinstance(result, Alternative), result
    regrind_kw = result.design_variables["remoagem1.power_kw"]
    fresh_tph = sum(sum(row) for row in request.feed_solids_tph)  # 500 t/h, das unidades do pedido
    expected = (PRIMARY_KW + regrind_kw) / fresh_tph
    assert regrind_kw > 0
    assert result.metrics.comminution_energy_kwh_t == pytest.approx(expected, rel=1e-6)
    assert expected > PRIMARY_KW / fresh_tph  # a remoagem soma energia
