from typing import Any

import pytest
from pydantic import ValidationError

from coreminer.plant.tariff import EnergyTariff, annual_energy_cost


def tariff(**k: Any) -> EnergyTariff:
    base: dict[str, Any] = {
        "currency": "BRL", "energy_peak_per_kwh": 1.0, "energy_offpeak_per_kwh": 0.5,
        "demand_peak_per_kw_month": 10.0, "demand_offpeak_per_kw_month": 5.0,
        "peak_share_of_energy": 0.2, "source": "valores fictícios de teste",
        "base_date": "2026-12",
    }  # fmt: skip
    return EnergyTariff.model_validate(base | k)


def test_hand_calc_with_taxes_inside() -> None:
    # energia: 1000·(0,2·1 + 0,8·0,5) = 600; demanda: 12·(100·10 + 100·5) = 18 000
    # (600 + 18 000) / (1 − 0,25) = 24 800
    assert annual_energy_cost(tariff(tax_rate=0.25), 1000, 100) == pytest.approx(24_800)


def test_contracted_demand_overrides_simultaneous() -> None:
    t = tariff(contracted_demand_peak_kw=200, contracted_demand_offpeak_kw=50)
    assert annual_energy_cost(t, 0, 999) == pytest.approx(12 * (200 * 10 + 50 * 5))


def test_invalid_inputs() -> None:
    with pytest.raises(ValidationError, match="demanda contratada"):
        tariff(contracted_demand_peak_kw=100)
    with pytest.raises(ValidationError):
        tariff(tax_rate=1.0)
    with pytest.raises(ValueError, match="negativas"):
        annual_energy_cost(tariff(), -1, 0)


def test_study_uses_tariff_and_refuses_double_price() -> None:
    from coreminer.plant.demo import didactic_request
    from coreminer.plant.study import PlantStudyRequest, run_plant_study

    body = didactic_request().model_dump(mode="json")
    t = tariff().model_dump(mode="json")
    s = run_plant_study(PlantStudyRequest.model_validate(body | {"tariff": t}))
    assert s.energy_cost_annual == pytest.approx(
        annual_energy_cost(tariff(), s.energy.annual_kwh, s.energy.simultaneous_demand_kw)
    )
    with pytest.raises(ValidationError, match="OU"):
        PlantStudyRequest.model_validate(body | {"tariff": t, "electricity_price_per_kwh": 0.4})
    with pytest.raises(ValidationError, match="câmbio"):
        PlantStudyRequest.model_validate(body | {"tariff": tariff(currency="USD").model_dump()})


def test_sheet_formula_matches_python_cost() -> None:
    """Recalcula a fórmula da aba 22 em Python e compara com annual_energy_cost."""
    from io import BytesIO

    from openpyxl import load_workbook

    from coreminer.plant.demo import didactic_request
    from coreminer.plant.export import build_xlsx
    from coreminer.plant.study import PlantStudyRequest, run_plant_study

    body = didactic_request().model_dump(mode="json")
    s = run_plant_study(
        PlantStudyRequest.model_validate(body | {"tariff": tariff(tax_rate=0.1).model_dump()})
    )
    wb = load_workbook(BytesIO(build_xlsx(s)))
    assert wb["14 Tarifas de energia"]["B7"].value.startswith("=SUM(")
    formula = wb["22 OPEX energia"]["B3"].value
    assert "'14 Tarifas de energia'!B6" in formula
    t = wb["14 Tarifas de energia"]
    kwh, kw = s.energy.annual_kwh, s.energy.simultaneous_demand_kw
    ep, eo, dp, do, share, tax = (t[f"B{i}"].value for i in range(1, 7))
    by_hand = (kwh * (share * ep + (1 - share) * eo) + 12 * (kw * dp + kw * do)) / (1 - tax)
    assert by_hand == pytest.approx(s.energy_cost_annual)
