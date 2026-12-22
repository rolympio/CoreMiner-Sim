from io import BytesIO
from typing import Any

import pytest
from openpyxl import load_workbook
from pydantic import ValidationError

from coreminer.plant.demo import didactic_request
from coreminer.plant.export import build_xlsx
from coreminer.plant.personnel import Position
from coreminer.plant.study import PlantStudyRequest, run_plant_study


def position(**k: Any) -> Position:
    base: dict[str, Any] = {
        "role": "Operador (fictício)", "posts": 2, "staff_per_post": 5, "monthly_salary": 1000,
        "months_paid_per_year": 13, "charges_rate": 0.5, "monthly_benefits": 100,
        "currency": "BRL", "source": "valores fictícios de teste", "base_date": "2026-12",
    }  # fmt: skip
    return Position.model_validate(base | k)


def test_hand_calc() -> None:
    # 10 pessoas × (1000·13·1,5 + 100·12) = 10 × 20 700 = 207 000
    p = position()
    assert p.headcount == 10
    assert p.annual_cost == pytest.approx(207_000)


def test_invalid_inputs() -> None:
    with pytest.raises(ValidationError):
        position(staff_per_post=0.5)
    with pytest.raises(ValidationError):
        position(monthly_salary=0)


def test_study_and_sheet() -> None:
    body = didactic_request().model_dump(mode="json")
    pos = [position().model_dump(), position(role="Gerente", staff_per_post=1).model_dump()]
    s = run_plant_study(PlantStudyRequest.model_validate(body | {"personnel": pos}))
    expected = 207_000 + 2 * (1000 * 13 * 1.5 + 1200)
    assert s.personnel_cost_annual == pytest.approx(expected)
    assert s.personnel_cost_per_t_feed == pytest.approx(expected / s.request.criteria.annual_feed_t)
    ws = load_workbook(BytesIO(build_xlsx(s)))["23 OPEX pessoal"]
    assert ws["I2"].value == "=D2*(E2*F2*(1+G2)+H2*12)"
    assert ws["I4"].value == "=SUM(I2:I3)"
    with pytest.raises(ValidationError, match="câmbio"):
        PlantStudyRequest.model_validate(
            body | {"personnel": [position(currency="USD").model_dump()]}
        )
