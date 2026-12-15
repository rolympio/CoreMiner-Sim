from typing import Any

import pytest

import coreminer.design.optimize as optimize
from coreminer.design.diagnose import Reason, diagnose
from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DesignRequest, Sourced
from coreminer.project import Project, SimulationResult, SpeciesSpec
from coreminer.solver.fixed_point import ConvergenceError

FAST: dict[str, Any] = {"popsize": 5, "maxiter": 8}


def _request(**changes: Any) -> DesignRequest:
    fields: dict[str, Any] = {
        "apertures_um": [1000.0, 500.0, 250.0, 125.0, 63.0],
        "species": [SpeciesSpec(id="minério", density_t_m3=3.5)],
        "feed_solids_tph": [[20.0], [25.0], [20.0], [15.0], [12.0], [8.0]],
        "feed_solids_percent": 70.0,
        "bond_wi_kwh_t": Sourced(value=12.0, origin="D"),
        "target_p80_um": 150.0,
    }
    return DesignRequest(**(fields | changes))


def _fail_if_simulated(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(project: Project) -> SimulationResult:
        raise AssertionError("o otimizador não deveria rodar")

    monkeypatch.setattr(optimize, "simulate", boom)


def test_target_below_smallest_aperture_rejected_before_optimizing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _fail_if_simulated(monkeypatch)
    request = _request(target_p80_um=40.0)
    before = request.model_dump()
    result = design_grinding(request, **FAST)
    assert result.status == "infeasible"
    assert result.project is None
    text = " ".join(result.diagnosis)
    assert "malha" in text
    assert "63" in text
    assert "40" in text
    assert request.model_dump() == before


def test_power_limit_reports_needed_and_allowed_power() -> None:
    request = _request(max_mill_power_kw=300.0)
    before = request.model_dump()
    result = design_grinding(request, **FAST)
    assert result.status == "infeasible"
    assert result.project is None
    text = " ".join(result.diagnosis)
    assert "potência máxima do moinho de 300 kW" in text
    assert "Bond estima 600 kW" in text
    assert request.model_dump() == before


def test_search_budget_is_not_labelled_physical_infeasibility(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Busca que não avalia nada: nenhum ponto foi rejeitado por motivo físico, então só aqui
    # o conselho de repetir a busca é honesto.
    monkeypatch.setattr(optimize, "differential_evolution", lambda *a, **k: None)
    result = design_grinding(_request(), **FAST)
    assert result.status == "infeasible"
    text = " ".join(result.diagnosis)
    assert "orçamento" in text
    assert "popsize" in text
    assert "outra semente" in text
    assert "Restrição ativa" not in text


def test_rejected_points_never_get_retry_advice() -> None:
    # Tolerância inatingível: pontos caem pela carga circulante; repetir a busca não resolve.
    result = design_grinding(_request(p80_tolerance=1e-5), **FAST)
    assert result.status == "infeasible"
    assert result.project is None
    text = " ".join(result.diagnosis)
    assert "Restrição ativa: P80 150 µm ± 0.001%" in text
    assert "melhor P80 obtido 150." in text
    assert f"carga circulante acima de {optimize.MAX_CIRCULATING_LOAD_PERCENT:.0f}%" in text
    assert "popsize" not in text


def test_cyclone_out_of_range_reports_pressure(monkeypatch: pytest.MonkeyPatch) -> None:
    def too_low(*args: Any, **kwargs: Any) -> None:
        raise ValueError("pressão 5.6 kPa fora da faixa 50 a 150 kPa (teste)")

    monkeypatch.setattr(optimize, "size_cyclone_battery", too_low)
    result = design_grinding(_request(), **FAST)
    assert result.status == "infeasible"
    assert result.project is None
    text = " ".join(result.diagnosis)
    assert "hidrociclones fora da faixa" in text
    assert "5.6 kPa" in text


def test_feed_off_grid_rejected_early(monkeypatch: pytest.MonkeyPatch) -> None:
    _fail_if_simulated(monkeypatch)
    request = _request(feed_solids_tph=[[0.0]] * 5 + [[100.0]])  # tudo abaixo de 63 µm
    result = design_grinding(request, **FAST)
    assert result.status == "infeasible"
    assert result.project is None
    assert "F80 da alimentação não é mensurável" in " ".join(result.diagnosis)


def test_ok_design_respects_generous_power_limit() -> None:
    result = design_grinding(_request(max_mill_power_kw=1500.0), **FAST)
    assert result.status == "ok", result.diagnosis
    assert result.mill is not None
    assert result.mill.absorbed_power_kw <= 1500.0


def test_ok_design_respects_tight_power_limit() -> None:
    free = design_grinding(_request(), **FAST)
    assert free.mill is not None
    limit = 1.1 * free.mill.absorbed_power_kw
    result = design_grinding(_request(max_mill_power_kw=limit), **FAST)
    assert result.status == "ok", result.diagnosis
    assert result.mill is not None
    assert result.mill.absorbed_power_kw <= limit


def test_no_convergence_anywhere(monkeypatch: pytest.MonkeyPatch) -> None:
    def never(project: Project) -> SimulationResult:
        raise ConvergenceError("nunca converge")

    monkeypatch.setattr(optimize, "simulate", never)
    result = design_grinding(_request(), **FAST)
    assert result.status == "infeasible"
    assert result.project is None
    assert any("convergência" in d for d in result.diagnosis)


def test_spec_unreachable_reports_best_p80_and_does_not_mutate() -> None:
    request = _request()
    before = request.model_dump()
    limit = optimize.MAX_CIRCULATING_LOAD_PERCENT
    lines = diagnose(request, Reason.SPEC_UNREACHABLE, best_p80_um=187.3, max_load_percent=limit)
    text = " ".join(lines)
    assert "187.3" in text
    assert "150" in text
    assert f"{limit:.0f}% (hipótese, origem D)" in text
    assert request.model_dump() == before


def test_search_budget_text_uses_budget_actually_used(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(optimize, "run_search", lambda *a, **k: [])
    result = optimize.design_grinding(_request(search_method="direct"), popsize=5, maxiter=8)
    text = " ".join(result.diagnosis)
    assert "orçamento de 135 avaliações" in text
    assert "fixo no padrão de 624 avaliações" in text
