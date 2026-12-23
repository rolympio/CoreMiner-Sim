import pytest

from coreminer.plant.criteria import DesignCriteria
from coreminer.plant.datasheet import grinding_mill_sheet

CRIT = DesignCriteria(
    nominal_tph={"value": 500, "origin": "D"}, effective_hours_per_year=7000, design_factor=1.1
)


def test_mill_sheet_splits_design_capacity() -> None:
    s = grinding_mill_sheet("MB-01", CRIT, 12, 1000, 100, operating_units=2, standby_units=1)
    assert s.design_tph_total == pytest.approx(550)  # fator de projeto aplicado uma vez
    assert s.unit_capacity_tph == pytest.approx(275)
    assert s.specific_energy_kwh_t == pytest.approx(8.2052, abs=1e-3)  # conta manual
    assert s.absorbed_kw_per_unit == pytest.approx(8.2052 * 275, rel=1e-4)
    assert s.commercial_models == []
    assert s.needs_vendor_confirmation


def test_mill_sheet_rejects_bad_units() -> None:
    with pytest.raises(ValueError, match="unidades"):
        grinding_mill_sheet("MB-01", CRIT, 12, 1000, 100, operating_units=0)


def test_crusher_sheet_uses_bond_with_crusher_limits() -> None:
    from coreminer.plant.datasheet import crusher_sheet

    s = crusher_sheet("BR-01", CRIT, 14, 150_000, 25_000, kind="britador de mandíbulas")
    # 10·14·(1/√25000 − 1/√150000) = 140·(0,0063246 − 0,0025820) = 0,52396 kWh/t
    assert s.specific_energy_kwh_t == pytest.approx(0.52396, abs=1e-4)
    assert s.kind == "britador de mandíbulas"
    assert any("britagem" in x for x in s.limitations)
    assert s.commercial_models == []


def test_cyclone_sheet_from_existing_design() -> None:
    import numpy as np

    from coreminer.plant.datasheet import cyclone_battery_sheet
    from coreminer.sizing import SizeGrid
    from coreminer.stream import Species, Stream

    feed = Stream(
        SizeGrid((500, 200, 100, 50)),
        (Species("ore", 2.8),),
        np.array([[90.0], [180], [150], [100], [80]]),
        900,
    )
    s = cyclone_battery_sheet("CY-01", feed, 100.0)
    assert s.operating_units >= 1
    assert s.unit_capacity_tph == pytest.approx(feed.solids_total_tph / s.operating_units)
    assert "Plitt" in s.model_equation
    assert s.needs_vendor_confirmation


def test_every_fed_unit_gets_a_sheet_without_invented_sizing() -> None:
    from coreminer.plant.demo import grinding_request, pelletizing_request
    from coreminer.plant.study import run_plant_study

    for req in (grinding_request(), pelletizing_request()):
        study = run_plant_study(req)
        tags = {s.tag for s in study.sheets}
        assert tags == {u.id for u in req.project.units}
        for sheet in study.sheets:
            assert sheet.commercial_models == []
            assert sheet.needs_vendor_confirmation
