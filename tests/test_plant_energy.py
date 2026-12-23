from typing import Any

import pytest

from coreminer.plant.criteria import DesignCriteria
from coreminer.plant.energy import EquipmentPower, mill_absorbed_kw, plant_energy

CRIT = DesignCriteria(nominal_tph={"value": 500, "origin": "D"}, effective_hours_per_year=7000)


def _eq(tag: str, kw: float, eta: float = 0.95, **k: Any) -> EquipmentPower:
    return EquipmentPower(
        tag=tag,
        area=k.pop("area", "moagem"),
        absorbed_kw={"value": kw, "origin": "D"},
        drive_efficiency={"value": eta, "origin": "D"},
        **k,
    )


def test_bond_hand_calc() -> None:
    # 10·12·(1/√100 − 1/√1000) = 120·(0,1 − 0,031623) = 8,2052 kWh/t; × 500 t/h
    assert mill_absorbed_kw(12, 1000, 100, 500) == pytest.approx(4102.6, abs=0.1)


def test_totals_and_standby() -> None:
    r = plant_energy(
        [
            _eq("MB-01", 3800, installed_kw=4000),
            _eq("BP-01", 100, area="bombas"),
            _eq("BP-02", 100, area="bombas", standby=True),
        ],
        CRIT,
    )
    assert r.items[0].electrical_kw == pytest.approx(4000)
    assert r.items[0].load_factor == pytest.approx(0.95)
    assert r.annual_kwh == pytest.approx((4000 + 100 / 0.95) * 7000)
    assert r.simultaneous_demand_kw == pytest.approx(4000 + 100 / 0.95)  # reserva fora
    assert r.installed_kw == 4000
    assert r.kwh_per_t_feed == pytest.approx(r.annual_kwh / 3_500_000)
    assert r.by_area_kwh["bombas"] == pytest.approx(100 / 0.95 * 7000)


@pytest.mark.parametrize(
    "eqs",
    [[_eq("A", 10), _eq("A", 10)], [_eq("A", 10, eta=1.2)], [_eq("A", 100, installed_kw=50)]],
)
def test_invalid(eqs: list[EquipmentPower]) -> None:
    with pytest.raises(ValueError, match=r"duplicadas|eficiência|menor"):
        plant_energy(eqs, CRIT)


def test_from_simulation_reports_missing_power() -> None:
    from coreminer.example import example_project
    from coreminer.plant.energy import equipment_from_simulation
    from coreminer.project import SimulationResult

    project = example_project()
    result = SimulationResult(
        streams=[],
        feeds=[],
        iterations=1,
        residual_history=[],
        global_residual_tph=0.0,
        unit_residual_tph={},
        unit_indicators={"moinho": {"Potência no eixo (kW)": 616.0}},
    )
    eqs, missing = equipment_from_simulation(project, result, 0.95)
    assert [(e.tag, e.absorbed_kw.value, e.installed_kw) for e in eqs] == [("moinho", 616.0, None)]
    assert eqs[0].area == "grinding"
    assert missing == ["misturador", "ciclone", "caixa"]
    assert plant_energy(eqs, CRIT).annual_kwh == pytest.approx(616 / 0.95 * 7000)
