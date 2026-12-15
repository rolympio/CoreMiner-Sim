"""Camada de busca global (coreminer.design.search) numa função suave de mínimo conhecido."""

from functools import cache
from typing import Any

import numpy as np
import pytest
import scipy.linalg
from numpy.typing import NDArray

import coreminer.design.optimize as optimize
from coreminer.design import search
from coreminer.design.diagnose import Reason, diagnose
from coreminer.design.memory import calc_memory
from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DesignRequest, DesignResult, Sourced
from coreminer.design.search import DETERMINISTIC, evaluation_budget, run_search
from coreminer.project import SpeciesSpec

# Quadrática deslocada em 3-D, faixas de escalas diferentes como no projeto (kW, µm, %).
BOUNDS = [(100.0, 2000.0), (75.0, 450.0), (30.0, 60.0)]
MINIMUM = np.array([1300.0, 180.0, 41.0])
SPAN = np.array([hi - lo for lo, hi in BOUNDS])
OTHERS = ("direct", "shgo", "dual_annealing", "bayesian")


def _quadratic(x: NDArray[np.float64]) -> float:
    return float(np.sum(((x - MINIMUM) / SPAN) ** 2))


def _best(method: str, budget: int, seed: int = 0) -> tuple[NDArray[np.float64], float, int]:
    visited = run_search(method, _quadratic, BOUNDS, seed=seed, budget=budget)  # type: ignore[arg-type]
    x, f = min(visited, key=lambda v: v[1])
    return x, f, len(visited)


def _random_best(budget: int, seed: int) -> float:
    rng = np.random.default_rng(seed)
    lo, hi = np.array(BOUNDS).T
    return min(_quadratic(lo + rng.random(3) * (hi - lo)) for _ in range(budget))


def test_budget_matches_differential_evolution_nominal_count() -> None:
    # popsize·dimensões·(maxiter + 1): FAST dos testes e o padrão de design_grinding.
    assert evaluation_budget(5, 8, 3) == 135
    assert evaluation_budget(8, 25, 3) == 624


@pytest.mark.parametrize("method", OTHERS)
def test_respects_budget_and_bounds(method: str) -> None:
    visited = run_search(method, _quadratic, BOUNDS, seed=0, budget=30)  # type: ignore[arg-type]
    assert 0 < len(visited) <= 30
    lo, hi = np.array(BOUNDS).T
    for x, f in visited:
        assert np.all(x >= lo)
        assert np.all(x <= hi)
        assert f == _quadratic(x)


@pytest.mark.parametrize("method", OTHERS)
def test_beats_random_sampling_with_same_budget(method: str) -> None:
    # Orçamento FAST (135); o SHGO gasta as primeiras ~60 avaliações nas buscas locais.
    budget = 135
    _, best, used = _best(method, budget)
    assert best < min(_random_best(budget, seed) for seed in range(3))
    assert used <= budget


def test_bayesian_finds_minimum_within_40_evaluations() -> None:
    x, f, used = _best("bayesian", 40)
    assert used == 40
    assert f < 1e-3  # erro relativo < ~3% da faixa em cada variável
    assert np.all(np.abs(x - MINIMUM) / SPAN < 0.04)


@pytest.mark.parametrize("method", sorted(DETERMINISTIC))
def test_deterministic_methods_ignore_seed(method: str) -> None:
    runs = [run_search(method, _quadratic, BOUNDS, seed=s, budget=40) for s in (0, 7)]  # type: ignore[arg-type]
    assert [x.tolist() for x, _ in runs[0]] == [x.tolist() for x, _ in runs[1]]


@pytest.mark.parametrize("method", ["dual_annealing", "bayesian"])
def test_stochastic_methods_repeat_with_same_seed(method: str) -> None:
    def points(seed: int) -> list[list[float]]:
        visited = run_search(method, _quadratic, BOUNDS, seed=seed, budget=25)  # type: ignore[arg-type]
        return [x.tolist() for x, _ in visited]

    assert points(3) == points(3)
    assert points(3) != points(4)


def test_unknown_method_rejected() -> None:
    with pytest.raises(ValueError, match="método de busca"):
        run_search("nelder_mead", _quadratic, BOUNDS, seed=0, budget=10)  # type: ignore[arg-type]


# Projeto completo (simulador no laço) com cada método, no orçamento FAST dos outros testes.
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


@cache
def _designed(method: str) -> DesignResult:
    return design_grinding(_request(search_method=method), **FAST)


def _assert_designed(result: DesignResult, method: str, budget: int) -> None:
    assert result.status == "ok", result.diagnosis
    assert result.achieved_p80_um is not None
    assert abs(result.achieved_p80_um / 150.0 - 1) <= 0.02
    assert result.search["search_method"] == method
    assert result.search["evaluation_budget"] == budget
    assert 0 < result.search["evaluations"] <= budget
    assert result.search["deterministic"] is (method in DETERMINISTIC)


# O SHGO não acha projeto confirmável com 135 avaliações (gasta-as em buscas locais perto de
# um canto de potência alta); fica no teste lento com o orçamento padrão.
@pytest.mark.parametrize("method", ["direct", "dual_annealing", "bayesian"])
def test_each_method_designs_within_tolerance_and_budget(method: str) -> None:
    _assert_designed(_designed(method), method, 135)


@pytest.mark.slow
def test_shgo_designs_with_default_budget() -> None:
    _assert_designed(design_grinding(_request(search_method="shgo")), "shgo", 624)


def test_default_method_records_differential_evolution() -> None:
    result = design_grinding(_request(), **FAST)
    assert result.search["search_method"] == "differential_evolution"
    assert result.search["deterministic"] is False
    assert 0 < result.search["evaluations"] <= result.search["evaluation_budget"] == 135


def test_memory_records_method_and_bayesian_is_experimental() -> None:
    request = _request(search_method="bayesian")
    result = _designed("bayesian")
    memory = calc_memory(request, result)
    assert "processo gaussiano" in memory["solver"]["search"]
    assert memory["optimizer"]["search_method"] == "bayesian"
    assert memory["optimizer"]["seed_used"] is True
    assert any("bayesiana" in note and "experimental" in note for note in result.experimental)
    direct_memory = calc_memory(_request(search_method="direct"), _designed("direct"))
    assert "scipy.optimize.direct" in direct_memory["solver"]["search"]
    assert direct_memory["optimizer"]["seed_used"] is False
    assert not any("bayesiana" in note for note in _designed("direct").experimental)


def test_search_budget_diagnosis_names_method_and_suggests_another(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(optimize, "run_search", lambda *a, **k: [])
    result = design_grinding(_request(search_method="direct"), **FAST)
    text = " ".join(result.diagnosis)
    assert "orçamento" in text
    assert "direct" in text
    assert "outro método" in text
    assert "outra semente" not in text  # direct ignora a semente
    # Pela requisição o orçamento não muda: o texto não pode prometer o contrário.
    assert "fixo no padrão de 624 avaliações" in text
    assert "Um popsize ou maxiter maior" not in text


def test_search_budget_diagnosis_for_stochastic_method_offers_seed() -> None:
    request = _request(search_method="bayesian")
    text = " ".join(
        diagnose(request, Reason.SEARCH_BUDGET, best_p80_um=170.0, evaluation_budget=624)
    )
    assert "(bayesian)" in text
    assert "outra semente" in text
    assert "fixo no padrão de 624 avaliações" in text


def _gp_data() -> tuple[NDArray[np.float64], NDArray[np.float64]]:
    rng = np.random.default_rng(0)
    x = rng.random((6, 3))
    return x, np.sin(x.sum(axis=1))


def test_gp_falls_back_to_larger_jitter(monkeypatch: pytest.MonkeyPatch) -> None:
    real = scipy.linalg.cho_factor

    def fragile(k: NDArray[np.float64], **kwargs: Any) -> Any:
        if k[0, 0] - 1.0 < 1e-3:  # só a diagonal reforçada passa
            raise np.linalg.LinAlgError("matriz não positiva definida (teste)")
        return real(k, **kwargs)

    monkeypatch.setattr(search, "cho_factor", fragile)
    x, y = _gp_data()
    mu, sd = search._GP(x, y).predict(x[:2])
    assert np.all(np.isfinite(mu))
    assert np.all(sd > 0)


def test_gp_reports_clear_error_when_no_factorization_works(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken(k: NDArray[np.float64], **kwargs: Any) -> Any:
        raise np.linalg.LinAlgError("sempre falha (teste)")

    monkeypatch.setattr(search, "cho_factor", broken)
    with pytest.raises(ValueError, match="processo gaussiano"):
        search._GP(*_gp_data())


def test_spec_unreachable_diagnosis_names_method() -> None:
    request = _request(search_method="shgo")
    text = " ".join(
        diagnose(request, Reason.SPEC_UNREACHABLE, best_p80_um=160.0, max_load_percent=400)
    )
    assert "Restrição ativa" in text
    assert "(busca: shgo)" in text
