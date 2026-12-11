import numpy as np
import pytest

from coreminer.equipment import load_equipment_types
from coreminer.equipments.cyclones import PlittCyclone, PlittCycloneParams
from coreminer.equipments.plant import CycloneBattery, Hpgr, VerticalMill
from coreminer.sizing import SizeGrid
from coreminer.stream import Species, Stream

GRID = SizeGrid((2000, 1000, 500, 250, 125, 63))
SPECIES = (Species("hematite", 5.0), Species("quartz", 2.65))
FEED = Stream(
    GRID, SPECIES, np.array([[5.0, 3], [20, 10], [30, 15], [20, 10], [10, 5], [5, 3], [5, 3]]), 300
)
GEOMETRY = {"cyclone_cm": 25, "inlet_cm": 6, "vortex_cm": 8, "apex_cm": 5, "free_vortex_cm": 60}


def make(cls: type, **change: object) -> object:
    return cls(cls.Params.model_validate({**cls.example_params(7), **change}))  # type: ignore[attr-defined]


def test_battery_behaves_like_one_cyclone_fed_with_its_share() -> None:
    battery = make(CycloneBattery, units_in_parallel=4)
    out = battery.calculate({"feed": FEED})  # type: ignore[attr-defined]
    quarter = Stream(GRID, SPECIES, FEED.solids_tph / 4, FEED.water_tph / 4)
    single = PlittCyclone(PlittCycloneParams(**GEOMETRY))
    expected = single.calculate({"feed": quarter})["overflow"]
    assert out["overflow"].solids_tph == pytest.approx(4 * expected.solids_tph)
    shown = battery.indicators({"feed": FEED})  # type: ignore[attr-defined]
    assert shown["Pressão (kPa)"] == pytest.approx(single.performance(quarter).pressure_kpa)


def test_more_cyclones_lower_the_pressure() -> None:
    few, many = (make(CycloneBattery, units_in_parallel=n) for n in (2, 8))

    def pressure(unit: object) -> float:
        value: float = unit.indicators({"feed": FEED})["Pressão (kPa)"]  # type: ignore[attr-defined]
        return value

    assert pressure(many) < pressure(few) / 5


def test_battery_forwards_warnings_and_effective_d50_from_wrapped_cyclone() -> None:
    overloaded = make(CycloneBattery, units_in_parallel=1)
    assert any("pressão alta" in w for w in overloaded.warnings({"feed": FEED}))  # type: ignore[attr-defined]
    underloaded = make(CycloneBattery, units_in_parallel=40)
    assert any("pressão baixa" in w for w in underloaded.warnings({"feed": FEED}))  # type: ignore[attr-defined]
    shown = make(CycloneBattery, units_in_parallel=4).indicators({"feed": FEED})  # type: ignore[attr-defined]
    assert "d50 efetivo (µm)" in shown
    assert "Cv no underflow (%)" in shown


def test_hpgr_conserves_mass_and_reports_capacity() -> None:
    press = make(Hpgr, k1_um=100, k2_um=1500)
    out = press.calculate({"feed": FEED})["product"]  # type: ignore[attr-defined]
    assert out.solids_by_species_tph == pytest.approx(FEED.solids_by_species_tph)
    assert out.solids_by_size_tph[0] < FEED.solids_by_size_tph[0]
    shown = press.indicators({"feed": FEED})  # type: ignore[attr-defined]
    assert shown["Capacidade (t/h)"] == pytest.approx(3600 * 1.4 * 0.035 * 1.5 * 2.8)
    assert shown["Potência (kW)"] == pytest.approx(2.0 * FEED.solids_total_tph)


def test_vertical_mill_follows_bond() -> None:
    mill = make(VerticalMill, power_kw=500)
    shown = mill.indicators({"feed": FEED})  # type: ignore[attr-defined]
    energy = 500 / FEED.solids_total_tph
    p80 = (1 / shown["F80 (µm)"] ** 0.5 + energy / (0.7 * 10 * 12)) ** -2
    assert shown["P80 de Bond (µm)"] == pytest.approx(p80)
    assert "P80 real (µm)" in shown
    out = mill.calculate({"feed": FEED})["product"]  # type: ignore[attr-defined]
    assert out.solids_by_species_tph == pytest.approx(FEED.solids_by_species_tph)
    before = GRID.cumulative_passing(FEED.solids_by_size_tph)
    assert np.all(GRID.cumulative_passing(out.solids_by_size_tph) >= before - 1e-12)


def test_vertical_mill_warns_when_actual_p80_diverges_from_bond() -> None:
    # Alimentação bimodal/fina com potência baixa: o recorte np.maximum desloca o P80 real.
    mill = make(VerticalMill, power_kw=10, uniformity=4.0)
    fine_feed = Stream(
        GRID, SPECIES, np.array([[5.0, 0], [0, 0], [0, 0], [0, 0], [5, 5], [15, 15], [25, 30]]), 80
    )
    warnings = mill.warnings({"feed": fine_feed})  # type: ignore[attr-defined]
    assert any("diverge mais de 5%" in w for w in warnings)


def test_every_installed_equipment_runs_with_its_example_values() -> None:
    for type_id, cls in load_equipment_types().items():
        params = cls.example_params(GRID.n_classes)
        if type_id == "beneficiation.species_split":
            params["recovery_to_concentrate"] = [0.9, 0.1]
        unit = cls(cls.Params.model_validate(params))
        inputs = {port: FEED for port in cls.inputs}
        out = unit.calculate(inputs)
        total = sum(s.solids_total_tph for s in out.values())
        assert total == pytest.approx(FEED.solids_total_tph * len(inputs)), type_id
        assert all(np.isfinite(v) for v in unit.indicators(inputs).values()), type_id
