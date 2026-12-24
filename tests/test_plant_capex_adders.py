from io import BytesIO
from typing import Any

import pytest
from openpyxl import load_workbook
from pydantic import ValidationError

from coreminer.plant.capex_adders import CapexAdder, apply_adders
from coreminer.plant.demo import didactic_request
from coreminer.plant.export import build_xlsx
from coreminer.plant.study import PlantStudyRequest, run_plant_study


def adder(**k: Any) -> CapexAdder:
    base: dict[str, Any] = {
        "name": "Civil (fictício)", "category": "civil", "basis": "pct_equipamentos",
        "amount": 0.2, "currency": "BRL", "level": "6-hipotese",
        "source": "valores fictícios de teste", "base_date": "2026-12",
    }  # fmt: skip
    return CapexAdder.model_validate(base | k)


def test_cumulative_subtotal() -> None:
    # equip 1000: civil 20% = 200; fixo 50; contingência 10% de (1000+200+50) = 125
    items = [adder(), adder(basis="fixo", amount=50), adder(basis="pct_subtotal", amount=0.1)]
    assert apply_adders(1000, items) == pytest.approx([200, 50, 125])
    with pytest.raises(ValidationError, match="fração"):
        adder(amount=20)


def test_study_and_sheet() -> None:
    body = didactic_request().model_dump(mode="json")
    items = [adder().model_dump(), adder(basis="pct_subtotal", amount=0.1).model_dump()]
    s = run_plant_study(PlantStudyRequest.model_validate(body | {"capex_adders": items}))
    eq = s.capex_total
    assert s.capex_adders_total == pytest.approx(0.2 * eq + 0.1 * 1.2 * eq)
    assert s.capex_grand_total == pytest.approx(eq + s.capex_adders_total)
    ws = load_workbook(BytesIO(build_xlsx(s)))["17 CAPEX adicionais"]
    assert ws["F3"].value.startswith("=D3*('16 CAPEX equipamentos'!S")
    assert "SUM(F$1:F2)" in ws["F3"].value
    assert ws["F4"].value == "=SUM(F2:F3)"
    with pytest.raises(ValidationError, match="câmbio"):
        PlantStudyRequest.model_validate(
            body | {"capex_adders": [adder(currency="USD").model_dump()]}
        )


def test_iron_hills_factors_file_is_valid_and_totals_3_72() -> None:
    import json
    from pathlib import Path

    data = json.loads(
        Path("docs/plant-design/dados/capex_fatores_iron_hills_2012.json").read_text("utf-8")
    )
    items = [CapexAdder.model_validate(x) for x in data["capex_adders"]]
    body = didactic_request().model_dump(mode="json")
    s = run_plant_study(PlantStudyRequest.model_validate(body | data))
    # equipamentos 100 → 100 + 272 = 372 (fator total 3,72 × E)
    assert sum(apply_adders(100, items)) == pytest.approx(272)
    assert s.capex_range is not None
