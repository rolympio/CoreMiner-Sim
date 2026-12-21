import json
import shutil
import subprocess
from functools import cache
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

import coreminer.design.optimize as optimize
from coreminer.design.memory import PACKAGE_DIR, calc_memory, git_state
from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DesignRequest, DesignResult, Sourced
from coreminer.equipment import load_equipment_types
from coreminer.project import SpeciesSpec

# Mesma busca curta de test_design_optimize (tempo de execução).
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
def _run(seed: int) -> DesignResult:
    return design_grinding(_request(seed=seed), **FAST)


def _within_tolerance(request: DesignRequest, result: DesignResult) -> None:
    assert result.status == "ok", result.diagnosis
    assert result.achieved_p80_um is not None
    assert abs(result.achieved_p80_um / request.target_p80_um - 1) <= request.p80_tolerance


def test_same_input_same_seed_same_result() -> None:
    again = design_grinding(_request(seed=0), **FAST)
    assert again.model_dump_json() == _run(0).model_dump_json()


def test_different_seeds_within_tolerance() -> None:
    for seed in (0, 1):
        _within_tolerance(_request(seed=seed), _run(seed))


def test_memory_contains_seed_tolerances_and_model_versions() -> None:
    request = _request()
    result = _run(0)
    memory = calc_memory(request, result)
    assert memory["status"] == "ok"
    assert memory["software"]["version"]
    assert "commit" in memory["software"]  # hash ou None fora de um checkout git
    optimizer = memory["optimizer"]
    assert optimizer["seed"] == 0
    assert optimizer["popsize"] == FAST["popsize"]
    assert optimizer["maxiter"] == FAST["maxiter"]
    assert set(optimizer["bounds"]) == {"power_kw", "d50c_um", "cyclone_feed_solids_percent"}
    tolerances = memory["tolerances"]
    assert tolerances["p80_relative"] == request.p80_tolerance
    # 100 t/h a 70% de sólidos: 1e-8 × 142,9 t/h de polpa (acima do piso de 1e-6 t/h).
    assert tolerances["global_residual_tph"] == pytest.approx(1e-8 * 100 / 0.7)
    assert "origem D" in tolerances["global_residual_rule"]
    assert tolerances["max_circulating_load_percent"] == optimize.MAX_CIRCULATING_LOAD_PERCENT
    types = load_equipment_types()
    assert result.project is not None
    expected = {u.type: types[u.type].version for u in result.project.units}
    assert memory["models"]["equipment"] == expected
    assert {"grinding.ball_mill_hf", "classification.cyclone_battery"} <= set(expected)
    assert "Austin" in memory["models"]["design"]["mill_power"]
    assert any("Austin" in r for r in memory["references"])
    assert memory["equations"]
    assert memory["experimental"] == result.experimental


def test_memory_is_json_serializable() -> None:
    for request, result in (
        (_request(), _run(0)),
        (_request(target_p80_um=1500.0), design_grinding(_request(target_p80_um=1500.0))),
    ):
        text = json.dumps(calc_memory(request, result))
        assert json.loads(text)["status"] == result.status


def test_commit_is_none_without_git(monkeypatch: pytest.MonkeyPatch) -> None:
    def failing(*args: Any, **kwargs: Any) -> Any:
        raise FileNotFoundError("git")

    monkeypatch.setattr(subprocess, "run", failing)
    state = git_state()
    assert state["commit"] is None
    assert state["dirty"] is None
    assert state["note"]
    monkeypatch.setattr(shutil, "which", lambda name: None)
    assert git_state()["commit"] is None


def _fake_git(monkeypatch: pytest.MonkeyPatch, *, top: str, status: str | None) -> list[list[str]]:
    """git falso: show-toplevel devolve `top`; status devolve `status` (None = falha)."""
    calls: list[list[str]] = []

    def run(args: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        assert "shell" not in kwargs
        assert kwargs["timeout"] > 0
        sub = args[1:]
        if sub[:2] == ["rev-parse", "--show-toplevel"]:
            return subprocess.CompletedProcess(args, 0, top + "\n", "")
        if sub[:2] == ["rev-parse", "HEAD"]:
            return subprocess.CompletedProcess(args, 0, "abc123\n", "")
        if sub[:1] == ["status"]:
            if status is None:
                return subprocess.CompletedProcess(args, 128, "", "erro")
            return subprocess.CompletedProcess(args, 0, status, "")
        if sub[:1] == ["ls-files"]:
            return subprocess.CompletedProcess(args, 0, "__init__.py\n", "")
        raise AssertionError(args)

    monkeypatch.setattr(shutil, "which", lambda name: "git")
    monkeypatch.setattr(subprocess, "run", run)
    return calls


def test_git_dirty_true_false_or_unknown(monkeypatch: pytest.MonkeyPatch) -> None:
    top = str(PACKAGE_DIR.parents[1])
    _fake_git(monkeypatch, top=top, status="")
    assert git_state() == {"commit": "abc123", "dirty": False, "note": None}
    _fake_git(monkeypatch, top=top, status=" M design/memory.py\n")
    assert git_state() == {"commit": "abc123", "dirty": True, "note": None}
    _fake_git(monkeypatch, top=top, status=None)
    assert git_state() == {"commit": "abc123", "dirty": None, "note": None}


def test_git_state_unknown_when_package_outside_repo(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = _fake_git(monkeypatch, top=str(tmp_path), status="")
    state = git_state()
    assert state["commit"] is None
    assert state["dirty"] is None
    assert "fora do repositório" in state["note"]
    assert str(tmp_path) not in state["note"]  # a nota não vaza o caminho absoluto do checkout
    assert not any(c[1:3] == ["rev-parse", "HEAD"] for c in calls)


def test_memory_records_git_state() -> None:
    software = calc_memory(_request(), _run(0))["software"]
    assert {"commit", "dirty", "note"} <= set(software)


def test_result_states_p80_tolerance_band() -> None:
    # O otimizador aceita qualquer P80 dentro de ±tolerância; o resultado deve dizer isso.
    request = _request()
    result = _run(0)
    assert result.achieved_p80_um is not None
    deviation = 100 * (result.achieved_p80_um / request.target_p80_um - 1)
    lines = [t for t in result.experimental if "faixa de tolerância" in t]
    assert len(lines) == 1
    assert f"{result.achieved_p80_um:.1f} µm" in lines[0]
    assert f"{request.target_p80_um:g} µm" in lines[0]
    assert f"{deviation:+.1f}%" in lines[0]
    assert "±2%" in lines[0]
    p80 = calc_memory(request, result)["p80"]
    assert p80["target_um"] == request.target_p80_um
    assert p80["achieved_um"] == result.achieved_p80_um
    assert p80["deviation_percent"] == pytest.approx(deviation)
    assert p80["tolerance_percent"] == pytest.approx(2.0)


def test_max_confirm_simulations_has_upper_bound() -> None:
    assert _request(max_confirm_simulations=10000).max_confirm_simulations == 10000
    with pytest.raises(ValidationError):
        _request(max_confirm_simulations=10001)


@pytest.mark.slow
def test_default_budget_meets_target_for_several_seeds() -> None:
    # Orçamento padrão de design_grinding (lento, ~1 min por semente): fora da suíte normal,
    # rodar com `uv run pytest -m slow`.
    for seed in (0, 1, 2):
        request = _request(seed=seed)
        _within_tolerance(request, design_grinding(request))


def test_memory_records_circulating_load_limit_source() -> None:
    result = DesignResult(status="infeasible")
    default = calc_memory(_request(), result)["tolerances"]
    assert default["max_circulating_load_percent"] == optimize.MAX_CIRCULATING_LOAD_PERCENT
    assert default["max_circulating_load_source"] == "hipótese, origem D"
    custom = calc_memory(_request(max_circulating_load_percent=600.0), result)["tolerances"]
    assert custom["max_circulating_load_percent"] == 600.0
    assert custom["max_circulating_load_source"] == "definido pelo usuário"


def test_memory_states_dirty_scope() -> None:
    scope = calc_memory(_request(), DesignResult(status="infeasible"))["software"]["dirty_scope"]
    assert "src/coreminer" in scope
    assert "pyproject.toml" in scope


def test_load_limit_origin_survives_json_round_trip() -> None:
    # Sem o campo (ou null): padrão 400%, origem D, mesmo depois de ida e volta em JSON.
    # Qualquer número, até 400, é valor do usuário.
    result = DesignResult(status="infeasible")
    limit = optimize.MAX_CIRCULATING_LOAD_PERCENT
    for request, origin in (
        (_request(), "hipótese, origem D"),
        (_request(max_circulating_load_percent=None), "hipótese, origem D"),
        (_request(max_circulating_load_percent=limit), "definido pelo usuário"),
    ):
        again = DesignRequest.model_validate_json(request.model_dump_json())
        assert again.circulating_load_limit_origin() == origin
        assert again.effective_max_circulating_load_percent == limit
        tolerances = calc_memory(again, result)["tolerances"]
        assert tolerances["max_circulating_load_percent"] == limit
        assert tolerances["max_circulating_load_source"] == origin


@pytest.mark.parametrize("changes", [{}, {"max_circulating_load_percent": 250.0, "seed": 3}])
def test_memory_carries_request_that_reproduces_it(changes: dict[str, Any]) -> None:
    request = _request(**changes)
    memory = calc_memory(request, DesignResult(status="infeasible"))
    copied = json.loads(json.dumps(memory))["request"]
    assert DesignRequest.model_validate(copied) == request
    assert copied["max_circulating_load_percent"] == changes.get("max_circulating_load_percent")
    assert copied["bond_wi_kwh_t"] == request.bond_wi_kwh_t.model_dump()
