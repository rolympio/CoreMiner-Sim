from io import BytesIO
from typing import Any

import pytest
from openpyxl import load_workbook
from pydantic import ValidationError

from coreminer.plant.demo import didactic_request
from coreminer.plant.export import build_xlsx
from coreminer.plant.opex import OpexItem
from coreminer.plant.study import PlantStudyRequest, run_plant_study


def item(**k: Any) -> OpexItem:
    base: dict[str, Any] = {
        "name": "Reagente (fictício)", "category": "reagente", "basis": "por_t_alimentada",
        "amount": 2.0, "currency": "BRL", "level": "6-hipotese",
        "source": "valores fictícios de teste", "base_date": "2026-12",
    }  # fmt: skip
    return OpexItem.model_validate(base | k)


def test_bases() -> None:
    assert item().annual_cost(1000, 5e6) == pytest.approx(2000)
    assert item(basis="por_ano", amount=500).annual_cost(1000, 5e6) == pytest.approx(500)
    assert item(basis="pct_capex_ano", amount=0.03).annual_cost(1000, 5e6) == pytest.approx(150e3)
    with pytest.raises(ValidationError, match="fração"):
        item(basis="pct_capex_ano", amount=3)


def test_study_and_sheet() -> None:
    body = didactic_request().model_dump(mode="json")
    items = [
        item().model_dump(),
        item(name="Manutenção", basis="pct_capex_ano", amount=0.02).model_dump(),
    ]
    s = run_plant_study(PlantStudyRequest.model_validate(body | {"opex_items": items}))
    feed = s.request.criteria.annual_feed_t
    assert s.opex_items_annual == pytest.approx(2.0 * feed + 0.02 * s.capex_total)
    ws = load_workbook(BytesIO(build_xlsx(s)))["24 OPEX insumos e manutenção"]
    assert ws["F2"].value == "=D2*'03 Critérios de projeto'!B3"
    assert ws["F3"].value.startswith("=D3*'16 CAPEX equipamentos'!S")
    assert ws["F4"].value == "=SUM(F2:F3)"
    with pytest.raises(ValidationError, match="câmbio"):
        PlantStudyRequest.model_validate(body | {"opex_items": [item(currency="USD").model_dump()]})
