import math
from typing import Any

import pytest
from pydantic import ValidationError

from coreminer.design.schema import DesignRequest, DesignResult, Sourced


def _request(**over: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "apertures_um": [1000.0, 500.0, 250.0],
        "species": [{"id": "hematita", "density_t_m3": 5.0}],
        "feed_solids_tph": [[10.0], [20.0], [30.0], [40.0]],
        "feed_solids_percent": 70.0,
        "bond_wi_kwh_t": {"value": 12.0, "origin": "C"},
        "target_p80_um": 150.0,
    }
    base.update(over)
    return base


def test_valid_request_defaults() -> None:
    r = DesignRequest.model_validate(_request())
    assert (r.p80_tolerance, r.seed) == (0.02, 0)
    assert r.max_mill_power_kw is None


def test_search_method_default_and_choices() -> None:
    assert DesignRequest.model_validate(_request()).search_method == "differential_evolution"
    chosen = DesignRequest.model_validate(_request(search_method="bayesian"))
    assert chosen.search_method == "bayesian"
    with pytest.raises(ValidationError, match="search_method"):
        DesignRequest.model_validate(_request(search_method="nelder_mead"))


def test_accepts_two_apertures() -> None:
    r = DesignRequest.model_validate(
        _request(apertures_um=[500.0, 250.0], feed_solids_tph=[[1.0], [2.0], [3.0]])
    )
    assert len(r.apertures_um) == 2


def test_rejects_non_positive_capacity() -> None:
    with pytest.raises(ValidationError, match="Alimentação total"):
        DesignRequest.model_validate(_request(feed_solids_tph=[[0.0]] * 4))


@pytest.mark.parametrize("bad", [0.0, -1.0, math.nan])
def test_rejects_non_finite_wi(bad: float) -> None:
    with pytest.raises(ValidationError):
        DesignRequest.model_validate(_request(bond_wi_kwh_t={"value": bad, "origin": "C"}))


@pytest.mark.parametrize("bad", [0.0, -5.0, math.nan])
def test_rejects_target_p80_not_positive(bad: float) -> None:
    with pytest.raises(ValidationError):
        DesignRequest.model_validate(_request(target_p80_um=bad))


@pytest.mark.parametrize("bad", [0.0, -1.0, math.nan])
def test_rejects_bad_density(bad: float) -> None:
    sp = [{"id": "h", "density_t_m3": bad}]
    with pytest.raises(ValidationError):
        DesignRequest.model_validate(_request(species=sp))


@pytest.mark.parametrize("apertures", [[500.0], [], [250.0, 500.0], [500.0, 500.0]])
def test_requires_valid_apertures(apertures: list[float]) -> None:
    rows = [[1.0]] * (len(apertures) + 1)
    with pytest.raises(ValidationError, match=r"peneira"):
        DesignRequest.model_validate(_request(apertures_um=apertures, feed_solids_tph=rows))


def test_feed_shape_must_match_grid() -> None:
    with pytest.raises(ValidationError, match="linhas"):
        DesignRequest.model_validate(_request(feed_solids_tph=[[1.0]] * 3))
    with pytest.raises(ValidationError, match="coluna"):
        DesignRequest.model_validate(_request(feed_solids_tph=[[1.0, 2.0]] * 4))


def test_rejects_negative_or_nan_feed() -> None:
    with pytest.raises(ValidationError):
        DesignRequest.model_validate(_request(feed_solids_tph=[[-1.0], [2.0], [3.0], [4.0]]))
    with pytest.raises(ValidationError):
        DesignRequest.model_validate(_request(feed_solids_tph=[[math.nan], [2.0], [3.0], [4.0]]))


@pytest.mark.parametrize("pct", [0.0, 100.0, 120.0])
def test_rejects_solids_percent_out_of_range(pct: float) -> None:
    with pytest.raises(ValidationError):
        DesignRequest.model_validate(_request(feed_solids_percent=pct))


@pytest.mark.parametrize("tol", [0.0, 1.0])
def test_rejects_tolerance_out_of_range(tol: float) -> None:
    with pytest.raises(ValidationError):
        DesignRequest.model_validate(_request(p80_tolerance=tol))


def test_origin_is_required_for_wi() -> None:
    with pytest.raises(ValidationError):
        DesignRequest.model_validate(_request(bond_wi_kwh_t={"value": 12.0}))
    with pytest.raises(ValidationError):
        DesignRequest.model_validate(_request(bond_wi_kwh_t={"value": 12.0, "origin": "Z"}))


def test_sourced_is_generic() -> None:
    assert Sourced[float](value=1.0, origin="A").origin == "A"


def test_result_defaults_empty() -> None:
    r = DesignResult(status="infeasible")
    assert r.mill is None
    assert (r.diagnosis, r.missing_data, r.experimental) == ([], [], [])


def test_rejects_more_apertures_than_project_allows() -> None:
    apertures = [1000.0 / 1.05**i for i in range(101)]  # decrescentes; Project aceita 100
    feed = [[1.0]] * 102
    with pytest.raises(ValidationError, match="no máximo 100 aberturas"):
        DesignRequest.model_validate(_request(apertures_um=apertures, feed_solids_tph=feed))
    ok = DesignRequest.model_validate(
        _request(apertures_um=apertures[:100], feed_solids_tph=feed[:101])
    )
    assert len(ok.apertures_um) == 100


def test_rejects_more_species_than_project_allows() -> None:
    species = [{"id": f"e{i}", "density_t_m3": 3.0} for i in range(51)]
    feed = [[1.0] * 51] * 4
    with pytest.raises(ValidationError, match="no máximo 50 espécies"):
        DesignRequest.model_validate(_request(species=species, feed_solids_tph=feed))
