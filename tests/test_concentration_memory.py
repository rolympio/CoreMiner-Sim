"""Memória de cálculo da síntese de concentração (CCDS Etapa 2, Task 7)."""

import json
from typing import Any

import pytest

from coreminer.design import synthesize
from coreminer.design.circuit import grinding_project
from coreminer.design.concentration_memory import concentration_memory
from coreminer.design.concentration_schema import ConcentrationRequest, RejectedCandidate
from coreminer.design.evaluate import P80_ALLOWANCE
from coreminer.design.schema import DesignResult
from coreminer.design.synthesize import VALIDATION_NOTICE, grinding_request, synthesize_circuit
from coreminer.design.topology import Topology, generate_topologies, rules_from_request
from design_fixtures import itabirito_request

RELAXED = {"min_fe_percent": 55.0, "max_sio2_percent": 8.0, "product_p80_um": 105.0}


def _reject(t: Topology, *_: Any, **__: Any) -> RejectedCandidate:
    return RejectedCandidate(
        topology_id=t.id, description=t.description, reason_code="spec_unreachable", reason="x"
    )


@pytest.fixture
def request_and_memory(
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[ConcentrationRequest, dict[str, Any]]:
    request = itabirito_request(**RELAXED, seed=11, max_candidates=4)
    project = grinding_project(grinding_request(request), 6000.0, 100.0, 300.0)
    ok = DesignResult(status="ok", project=project)
    monkeypatch.setattr(synthesize, "design_grinding", lambda *a, **k: ok)
    monkeypatch.setattr(synthesize, "evaluate_candidate", _reject)
    return request, concentration_memory(request, synthesize_circuit(request))


def test_memory_contains_full_request_topology_ids_and_seed(
    request_and_memory: tuple[ConcentrationRequest, dict[str, Any]],
) -> None:
    request, memory = request_and_memory
    json.dumps(memory)  # serializável
    assert ConcentrationRequest.model_validate(memory["request"]) == request
    ids = [t.id for t in generate_topologies(rules_from_request(request))]
    assert [t["id"] for t in memory["topologies"]["generated"]] == ids
    assert memory["topologies"]["evaluated_ids"] == ids[:4]
    assert memory["topologies"]["n_rejected"] == 4
    assert memory["search"]["seed"] == 11
    assert memory["search"]["evaluations_per_candidate"] == request.evaluations_per_candidate
    assert memory["search"]["stopped_by"] == "max_candidates"
    assert memory["tolerances"]["p80_allowance"] == P80_ALLOWANCE
    assert len(memory["grammar"]["version"]) == 8
    assert {"commit", "dirty", "version"} <= set(memory["software"])
    assert memory["grinding"]["infeasible"] is False
    assert memory["grinding"]["memory"]["request"]["target_p80_um"] == 105.0


def test_experimental_lists_origin_d_and_energy_scope_note(
    request_and_memory: tuple[ConcentrationRequest, dict[str, Any]],
) -> None:
    _, memory = request_and_memory
    text = " ".join(memory["experimental"])
    assert "só a de cominuição" in text
    assert "origem D" in text
    assert "comparativo" in text
    assert VALIDATION_NOTICE in memory["experimental"]
    assert memory["origin_d"]
    assert all("origem D" in line for line in memory["origin_d"])


def test_memory_says_when_grinding_was_infeasible(monkeypatch: pytest.MonkeyPatch) -> None:
    bad = DesignResult(status="infeasible", diagnosis=["Restrição ativa: teto de potência."])
    monkeypatch.setattr(synthesize, "design_grinding", lambda *a, **k: bad)
    request = itabirito_request()
    result = synthesize_circuit(request)
    assert result.status == "no_feasible"
    memory = concentration_memory(request, result)
    assert memory["grinding"]["infeasible"] is True
    assert "inviável" in memory["grinding"]["note"]
    assert memory["grinding"]["not_needed"] is False


def test_memory_says_when_grinding_was_not_needed(monkeypatch: pytest.MonkeyPatch) -> None:
    fine = DesignResult(status="no_grinding_needed", specific_energy_kwh_t=0.0)
    monkeypatch.setattr(synthesize, "design_grinding", lambda *a, **k: fine)
    request = itabirito_request(**RELAXED)
    memory = concentration_memory(request, synthesize_circuit(request))
    assert memory["grinding"]["infeasible"] is False
    assert memory["grinding"]["not_needed"] is True
    assert "inviável" not in memory["grinding"]["note"]
