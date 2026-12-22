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
