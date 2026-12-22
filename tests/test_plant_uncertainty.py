from io import BytesIO
from typing import Any

import pytest
from openpyxl import load_workbook
from pydantic import ValidationError

from coreminer.plant.demo import didactic_request
from coreminer.plant.export import build_xlsx
from coreminer.plant.study import PlantStudyRequest, run_plant_study
from coreminer.plant.uncertainty import CapexUncertainty


def unc(**k: Any) -> CapexUncertainty:
    base: dict[str, Any] = {
        "aace_class": 5, "low_fraction": -0.3, "high_fraction": 0.5,
        "source": "valores fictícios de teste",
    }  # fmt: skip
    return CapexUncertainty.model_validate(base | k)


def test_bounds_and_validation() -> None:
    assert unc().bounds(1000) == pytest.approx((700, 1500))
    with pytest.raises(ValidationError):
        unc(low_fraction=0.1)
    with pytest.raises(ValidationError, match="nula"):
        unc(low_fraction=0, high_fraction=0)


def test_study_and_sheet() -> None:
    body = didactic_request().model_dump(mode="json")
    s = run_plant_study(
        PlantStudyRequest.model_validate(body | {"capex_uncertainty": unc().model_dump()})
    )
    assert s.capex_range == pytest.approx((0.7 * s.capex_grand_total, 1.5 * s.capex_grand_total))
    ws = load_workbook(BytesIO(build_xlsx(s)))["25 Incerteza CAPEX"]
    assert ws["B6"].value == "=B5*(1+B2)"
    assert ws["B5"].value.startswith("='16 CAPEX equipamentos'!S")
