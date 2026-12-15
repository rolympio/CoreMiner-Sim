from typing import Any

import pytest

from coreminer.design.completeness import completeness_report
from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DesignRequest, Sourced
from coreminer.project import SpeciesSpec

FAST: dict[str, Any] = {"popsize": 5, "maxiter": 8}


def _request(origin: str = "E", **changes: Any) -> DesignRequest:
    fields: dict[str, Any] = {
        "apertures_um": [1000.0, 500.0, 250.0, 125.0, 63.0],
        "species": [SpeciesSpec(id="minério", density_t_m3=3.5)],
        "feed_solids_tph": [[20.0], [25.0], [20.0], [15.0], [12.0], [8.0]],
        "feed_solids_percent": 70.0,
        "bond_wi_kwh_t": Sourced(value=12.0, origin=origin),
        "target_p80_um": 150.0,
    }
    return DesignRequest(**(fields | changes))


def test_missing_wi_is_listed() -> None:
    missing, assumed = completeness_report(_request("E"))
    wi = [m for m in missing if "Índice de trabalho de Bond" in m]
    assert len(wi) == 1
    assert "indispensável" in wi[0]
    assert any("preliminar" in a for a in assumed)


def test_assumed_mill_kinetics_listed_as_origin_d() -> None:
    _, assumed = completeness_report(_request("A"))
    assert any("cinética" in a and "origem D" in a for a in assumed)
    assert not any("preliminar" in a for a in assumed)


def test_measured_wi_not_flagged() -> None:
    missing, _ = completeness_report(_request("A"))
    assert not any("Bond" in m for m in missing)


@pytest.mark.parametrize(
    ("status", "changes"),
    [
        ("ok", {}),
        ("no_grinding_needed", {"target_p80_um": 1500.0}),
        ("infeasible", {"target_p80_um": 30.0}),  # abaixo da menor abertura (63 µm): rejeição cedo
    ],
)
def test_design_result_carries_missing_data_without_duplicates(
    status: str, changes: dict[str, Any]
) -> None:
    result = design_grinding(_request("E", **changes), **FAST)
    assert result.status == status
    assert any("Índice de trabalho de Bond" in m for m in result.missing_data)
    assert any("cinética" in e and "origem D" in e for e in result.experimental)
    assert any("preliminar" in e for e in result.experimental)
    assert len(result.experimental) == len(set(result.experimental))


def test_wi_text_says_it_only_checks_bond_and_kinetics_govern_power() -> None:
    missing, assumed = completeness_report(_request("E"))
    wi = next(m for m in missing if "Índice de trabalho de Bond" in m)
    assert "verificação de Bond" in wi
    assert "define a energia específica e a potência" not in wi
    kinetics = next(m for m in missing if "cinéticos" in m)
    assert "indispensável" in kinetics
    assert "potência" in kinetics
    preliminary = next(a for a in assumed if "preliminar" in a)
    assert "verificação de Bond" in preliminary
