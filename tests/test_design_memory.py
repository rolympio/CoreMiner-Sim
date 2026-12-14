import json
import shutil
import subprocess
from functools import cache
from typing import Any

import pytest

import coreminer.design.optimize as optimize
from coreminer.design.memory import calc_memory, git_commit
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
    assert tolerances["global_residual_tph"] == 1e-6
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
    assert git_commit() is None
    monkeypatch.setattr(shutil, "which", lambda name: None)
    assert git_commit() is None


@pytest.mark.slow
def test_default_budget_meets_target_for_several_seeds() -> None:
    # Orçamento padrão de design_grinding (lento, ~1 min por semente): fora da suíte normal,
    # rodar com `uv run pytest -m slow`.
    for seed in (0, 1, 2):
        request = _request(seed=seed)
        _within_tolerance(request, design_grinding(request))
