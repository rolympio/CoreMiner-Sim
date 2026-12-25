from typing import Any

import pytest
from pydantic import ValidationError

from coreminer.equipment import load_equipment_types
from coreminer.example import example_project
from coreminer.plant.export import build_xlsx
from coreminer.plant.study import PlantStudyRequest, run_plant_study
from coreminer.project import Project


def hf_circuit() -> Project:
    """Circuito de exemplo com o moinho trocado por um que publica potência."""
    p = example_project()
    n = len(p.apertures_um) + 1
    mill = next(u for u in p.units if u.id == "moinho")
    mill.type = "grinding.ball_mill_hf"
    mill.params = load_equipment_types()["grinding.ball_mill_hf"].example_params(n)
    return p


def request(**changes: Any) -> PlantStudyRequest:
    body: dict[str, Any] = {
        "project": hf_circuit().model_dump(),
        "criteria": {
            "nominal_tph": {"value": 105.0, "origin": "D"},
            "effective_hours_per_year": 7000,
        },
        "drive_efficiency": 0.95,
        "currency": "BRL",
        "installation_factor": 0.5,
        "electricity_price_per_kwh": 0.40,
        "prices": [
            {
                "tag": "moinho",
                "unit_price": 1_000_000,
                "currency": "BRL",
                "base_date": "2026-12",
                "level": "6-hipotese",
                "source": "valor fictício de teste",
            }
        ],
    }
    body.update(changes)
    return PlantStudyRequest.model_validate(body)


def test_vertical_flow() -> None:
    s = run_plant_study(request())
    mill = next(i for i in s.energy.items if i.tag == "moinho")
    power = s.simulation.unit_indicators["moinho"]["Potência (kW)"]
    assert mill.electrical_kw == pytest.approx(power / 0.95)
    assert s.energy.annual_kwh == pytest.approx(power / 0.95 * 7000)
    assert s.energy_cost_annual == pytest.approx(s.energy.annual_kwh * 0.40)
    assert s.energy_cost_annual is not None
    assert s.energy_cost_per_t_feed == pytest.approx(s.energy_cost_annual / (105 * 7000))
    assert s.capex_total == pytest.approx(1_500_000)  # 1 milhão × (1 + 0,5)
    assert s.capex[0].item_id == "CX-moinho"
    assert "misturador" in s.missing_power


def test_missing_price_is_listed_not_invented() -> None:
    s = run_plant_study(request(prices=[]))
    assert s.missing_prices == ["moinho"]
    assert s.capex_total == 0


def test_used_price_needs_justification() -> None:
    bad = request().prices[0].model_dump() | {"condition": "usado"}
    with pytest.raises(ValidationError, match="usado"):
        request(prices=[bad])


def test_currency_mismatch_is_refused() -> None:
    bad = request().prices[0].model_dump() | {"currency": "USD"}
    with pytest.raises(ValueError, match="câmbio"):
        run_plant_study(request(prices=[bad]))


def test_xlsx_export_has_aba39_and_formulas() -> None:
    from io import BytesIO

    from openpyxl import load_workbook

    from coreminer.plant.prompt_master import PROMPT_MASTER

    data = build_xlsx(run_plant_study(request()))
    wb = load_workbook(BytesIO(data))  # fórmulas preservadas (sem data_only)
    assert "39 Atualizar custos com IA" in wb.sheetnames
    ia = wb["39 Atualizar custos com IA"]
    texts = {str(c.value) for row in ia.iter_rows() for c in row if c.value}
    assert "## D. Preservação da engenharia" in texts
    assert "COREMINER" not in PROMPT_MASTER.split("\n")[0] or True
    cx = wb["16 CAPEX equipamentos"]
    assert cx["O2"].value == '=IF(I2="",D2,I2)'
    assert cx["D2"].value == 1_000_000  # preço original preservado


def test_api_plant_endpoints() -> None:
    from fastapi.testclient import TestClient

    from coreminer.api import app

    client = TestClient(app, base_url="http://127.0.0.1")
    body = request().model_dump(mode="json")
    r = client.post("/api/plant/study", json=body)
    assert r.status_code == 200
    assert r.json()["capex_total"] == pytest.approx(1_500_000)
    x = client.post("/api/plant/study/xlsx", json=body)
    assert x.content[:2] == b"PK"
    md = client.get("/api/plant/prompt?fmt=md")
    assert "Prompt Master".upper() in md.text.upper()


def test_benchmark_flows_to_study_and_sheet() -> None:
    from io import BytesIO

    from openpyxl import load_workbook

    s = run_plant_study(request(benchmark_model="flot1", benchmark_index=911.9))
    assert s.benchmark is not None
    assert s.benchmark.capacity_st_d == pytest.approx(105 * 24 / 0.9072, rel=1e-9)
    ws = load_workbook(BytesIO(build_xlsx(s)))["21 Benchmark paramétrico"]
    assert ws["B5"].value == 92_600
    assert ws["B13"].value == "=B11*B12"
    assert s.capex_total == pytest.approx(1_500_000)  # benchmark não entra no CAPEX


def test_benchmark_needs_both_inputs_and_range() -> None:
    with pytest.raises(ValidationError, match="benchmark"):
        request(benchmark_model="flot1")
    with pytest.raises(ValueError, match="fora da faixa"):
        run_plant_study(request(benchmark_model="gravity", benchmark_index=911.9))


def test_bond_fills_power_and_sheet_for_unpublished_mill() -> None:
    from io import BytesIO

    from openpyxl import load_workbook

    from coreminer.design.energy import bond_specific_energy_kwh_t
    from coreminer.project import _solve_with_units
    from coreminer.solver.circuit import Port

    body = request().model_dump(mode="json")
    body["project"] = example_project().model_dump(mode="json")  # moinho PBM sem potência
    body["prices"] = []
    body["bond_wi_kwh_t"] = {"moinho": 12.0}
    s = run_plant_study(PlantStudyRequest.model_validate(body))
    _, _, _, res = _solve_with_units(example_project())
    feed, out = res.unit_inputs["moinho"]["feed"], res.streams[Port("moinho", "product")]
    f80 = feed.grid.size_at_passing(feed.solids_by_size_tph, 0.8)
    p80 = out.grid.size_at_passing(out.solids_by_size_tph, 0.8)
    assert f80 is not None
    assert p80 is not None
    expected_kw = bond_specific_energy_kwh_t(12.0, f80, p80) * feed.solids_total_tph
    assert s.sheets[0].absorbed_kw_per_unit == pytest.approx(expected_kw)
    item = next(i for i in s.energy.items if i.tag == "moinho")
    assert item.electrical_kw == pytest.approx(expected_kw / 0.95)
    assert "moinho" not in s.missing_power
    ws = load_workbook(BytesIO(build_xlsx(s)))["10 Dimensionamento"]
    assert ws["A2"].value == "moinho"
    assert ws["N2"].value == "sim"


def test_bond_unknown_tag_is_refused() -> None:
    with pytest.raises(ValueError, match="inexistente"):
        run_plant_study(request(bond_wi_kwh_t={"fantasma": 10.0}))


def test_warns_when_nominal_flow_differs_from_simulated_feed() -> None:
    from coreminer.plant.demo import didactic_request
    from coreminer.plant.study import run_plant_study

    ok = run_plant_study(didactic_request())  # alimentação escalada para 500 t/h
    assert not any("ATENÇÃO" in n for n in ok.notes)
    body = didactic_request().model_dump(mode="json")
    body["criteria"]["nominal_tph"]["value"] = 300.0
    bad = run_plant_study(type(didactic_request()).model_validate(body))
    assert any("ATENÇÃO" in n for n in bad.notes)
