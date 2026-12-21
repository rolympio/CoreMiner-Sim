from typing import Any

import pytest
from pydantic import ValidationError

from coreminer.design.concentration_schema import (
    SYNTHESIS_MAX_APERTURES,
    ConcentrationRequest,
    ConcentrationResult,
)
from design_fixtures import itabirito_request, wide_grid_body


def _dump(**over: Any) -> dict[str, Any]:
    d = itabirito_request().model_dump(mode="json")
    d.update(over)
    return d


def test_accepts_itabirito_request() -> None:
    r = itabirito_request()
    assert r.allowed_technologies is None
    assert (r.max_flotation_stages, r.max_candidates, r.time_budget_s) == (2, 60, 900.0)
    assert r.evaluations_per_candidate == 30
    assert sum(sum(row) for row in r.feed_solids_tph) == pytest.approx(500.0)


@pytest.mark.parametrize("missing", ["fe_percent", "sio2_percent"])
def test_rejects_species_without_fe_or_sio2(missing: str) -> None:
    sp = _dump()["species"]
    sp[0][missing] = None
    with pytest.raises(ValidationError, match="fe_percent e sio2_percent"):
        ConcentrationRequest.model_validate(_dump(species=sp))


def test_requires_two_species() -> None:
    sp = _dump()["species"][:1]
    rows = [[row[0]] for row in _dump()["feed_solids_tph"]]
    with pytest.raises(ValidationError, match="pelo menos 2 espécies"):
        ConcentrationRequest.model_validate(_dump(species=sp, feed_solids_tph=rows))


@pytest.mark.parametrize(
    "over",
    [
        {"min_fe_percent": 100.1},
        {"min_fe_percent": 0},
        {"max_sio2_percent": -0.1},
        {"max_sio2_percent": 100.1},
    ],
)
def test_rejects_fe_above_100_and_sio2_negative(over: dict[str, float]) -> None:
    with pytest.raises(ValidationError):
        ConcentrationRequest.model_validate(_dump(**over))


def test_rejects_technology_in_both_allowed_and_forbidden() -> None:
    with pytest.raises(ValidationError, match="permitida e proibida"):
        ConcentrationRequest.model_validate(
            _dump(allowed_technologies=["magnetic", "spiral"], forbidden_technologies=["spiral"])
        )


def test_rejects_unknown_technology() -> None:
    with pytest.raises(ValidationError):
        ConcentrationRequest.model_validate(_dump(forbidden_technologies=["laser"]))


def test_json_round_trip_equal() -> None:
    r = itabirito_request(allowed_technologies=["magnetic"], min_fe_recovery_percent=60.0)
    assert ConcentrationRequest.model_validate_json(r.model_dump_json()) == r


def test_rejects_too_many_apertures_and_species() -> None:
    ap = [float(1000 - i) for i in range(21)]
    with pytest.raises(ValidationError, match="no máximo 20 aberturas"):
        ConcentrationRequest.model_validate(_dump(apertures_um=ap))
    sp = [
        {"id": f"s{i}", "density_t_m3": 3.0, "fe_percent": 1, "sio2_percent": 1} for i in range(51)
    ]
    with pytest.raises(ValidationError, match="no máximo 50 espécies"):
        ConcentrationRequest.model_validate(_dump(species=sp))


@pytest.mark.parametrize(
    ("over", "msg"),
    [
        ({"feed_solids_tph": [[1.0, 1.0]]}, "linhas"),
        ({"feed_solids_tph": [[1.0]] * 9}, "uma coluna por espécie"),
        ({"feed_solids_tph": [[-1.0, 1.0]] * 9}, "não negativos"),
        ({"feed_solids_tph": [[0.0, 0.0]] * 9}, "maior que zero"),
        ({"feed_solids_tph": [[1e308, 1e308]] * 9}, "não é um número finito"),
        ({"bond_wi_kwh_t": {"value": 0.0, "origin": "D"}}, "Bond Wi"),
    ],
)
def test_feed_checks(over: dict[str, Any], msg: str) -> None:
    with pytest.raises(ValidationError, match=msg):
        ConcentrationRequest.model_validate(_dump(**over))


def test_result_defaults() -> None:
    res = ConcentrationResult(status="infeasible_request")
    assert res.alternatives == []
    assert res.grinding is None
    assert res.stopped_by is None


def test_synthesis_accepts_20_apertures_and_rejects_21() -> None:
    assert SYNTHESIS_MAX_APERTURES == 20
    assert ConcentrationRequest.model_validate(wide_grid_body(20))
    with pytest.raises(ValueError, match=r"Malha: a síntese aceita no máximo 20 aberturas.*21"):
        ConcentrationRequest.model_validate(wide_grid_body(21))
