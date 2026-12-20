import io
from typing import Any

import numpy as np
import openpyxl
import pytest
from fastapi.testclient import TestClient

from coreminer.api import app
from coreminer.equipment import Equipment
from coreminer.equipments.classification import IdealScreen
from coreminer.equipments.dewatering import DewateringScreen
from coreminer.equipments.gravity_models import KnelsonConcentrator
from coreminer.sizing import SizeGrid
from coreminer.stream import Species, Stream


@pytest.mark.parametrize(
    ("model", "field", "control", "changed"),
    [
        (IdealScreen, "units_in_parallel", "efficiency", 0.65),
        (KnelsonConcentrator, "units_in_parallel", "max_heavy_recovery_pct", 55.0),
        (DewateringScreen, "screen_width_m", "screen_length_m", 1.829),
    ],
)
@pytest.mark.parametrize("factor", [2, 3, 5])
@pytest.mark.parametrize("scale", [0.25, 1.0, 4.0])
@pytest.mark.parametrize("water", [80.0, 240.0])
def test_capacity_sensitivity(
    model: type[Equipment[Any]],
    field: str,
    control: str,
    changed: float,
    factor: int,
    scale: float,
    water: float,
) -> None:
    grid = SizeGrid((2000, 1000, 500, 250, 125, 63))
    species = (Species("hematite", 5.0), Species("quartz", 2.65))
    solids = scale * np.array([[10.0, 6], [20, 12], [25, 15], [20, 12], [12, 8], [8, 5], [5, 2]])
    feed = Stream(grid, species, solids, water * scale)
    partial = Stream(grid, species, solids / factor, feed.water_tph / factor)
    params = model.example_params(grid.n_classes)

    def evaluate(
        stream: Stream, changes: dict[str, float]
    ) -> tuple[dict[str, Stream], dict[str, float]]:
        unit = model(model.Params.model_validate(params | changes))
        inputs = {"feed": stream}
        outputs = unit.calculate(inputs)
        np.testing.assert_allclose(
            sum(out.solids_tph for out in outputs.values()), stream.solids_tph, rtol=0, atol=1e-10
        )
        assert sum(out.water_tph for out in outputs.values()) == pytest.approx(
            stream.water_tph, rel=0, abs=1e-10
        )
        return outputs, unit.indicators(inputs)

    base, indicators = evaluate(feed, {})
    scaled, reported = evaluate(feed, {field: params[field] * factor})
    split, _ = evaluate(partial, {})
    positive, _ = evaluate(feed, {control: changed})
    if model is DewateringScreen:
        assert reported["Área geométrica da tela (m²)"] == pytest.approx(
            factor * indicators["Área geométrica da tela (m²)"]
        )
        for label in (
            "Sólidos por largura (t/h/m)",
            "Sólidos por área (t/h/m²)",
            "Polpa por área (m³/h/m²)",
        ):
            assert reported[label] == pytest.approx(indicators[label] / factor)
        for label in (
            "Umidade prevista no oversize (%)",
            "Velocidade de transporte (m/s)",
            "Sólidos por unidade (t/h)",
            "Polpa por unidade (m³/h)",
        ):
            assert reported[label] == indicators[label]
    else:
        assert reported == pytest.approx({key: value / factor for key, value in indicators.items()})
    assert set(base) == set(scaled) == set(split) == set(positive)
    for port, reference in base.items():
        np.testing.assert_array_equal(scaled[port].solids_tph, reference.solids_tph)
        assert scaled[port].water_tph == reference.water_tph
        np.testing.assert_allclose(
            factor * split[port].solids_tph, reference.solids_tph, rtol=0, atol=1e-10
        )
        assert factor * split[port].water_tph == pytest.approx(
            reference.water_tph, rel=0, abs=1e-10
        )
    assert any(
        abs(positive[k].water_tph - v.water_tph) > 1e-8
        or np.max(np.abs(positive[k].solids_tph - v.solids_tph)) > 1e-8
        for k, v in base.items()
    )


@pytest.mark.parametrize("model", [IdealScreen, KnelsonConcentrator, DewateringScreen])
def test_capacity_api_and_excel(model: type[Equipment[Any]]) -> None:
    params = model.example_params(3)
    if model is DewateringScreen:
        params.update(screen_width_m=2.0, screen_length_m=4.0)
    else:
        params["units_in_parallel"] = 2
    project = {
        "apertures_um": [500, 125],
        "species": [{"id": "A", "density_t_m3": 2.0}, {"id": "B", "density_t_m3": 4.0}],
        "units": [{"id": "U1", "type": model.type_id, "params": params}],
        "connections": [],
        "feeds": [
            {
                "target": {"unit": "U1", "port": "feed"},
                "solids_tph": [[10, 20], [10, 10], [0, 10]],
                "water_tph": 40.0,
            }
        ],
    }
    client = TestClient(app, base_url="http://127.0.0.1")
    before = client.post("/api/simulate", json=project)
    assert before.status_code == 200, before.text
    assert not any("Utilização" in k for k in before.json()["unit_indicators"]["U1"])
    n = params.get("units_in_parallel", 1)
    params.update(rated_solids_tph=48 / n, rated_pulp_m3h=60 / n)
    response = client.post("/api/simulate", json=project)
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["streams"] == before.json()["streams"]
    assert result["example_units"] == before.json()["example_units"]
    values = result["unit_indicators"]["U1"]
    assert values["Sólidos por unidade (t/h)"] == 60 / n
    assert values["Polpa por unidade (m³/h)"] == 60 / n
    assert values["Capacidade total de sólidos (t/h)"] == 48
    assert values["Capacidade total de polpa (m³/h)"] == 60
    assert values["Utilização de sólidos (%)"] == 125
    assert values["Utilização hidráulica (%)"] == 100
    assert len(result["warnings"]) == 1
    assert "125" in result["warnings"][0]
    if model is DewateringScreen:
        assert values["Área geométrica da tela (m²)"] == 8
        assert values["Sólidos por largura (t/h/m)"] == 30
        assert values["Sólidos por área (t/h/m²)"] == 7.5
        assert values["Polpa por área (m³/h/m²)"] == 7.5
    exported = client.post("/api/export/xlsx", json=project)
    assert exported.status_code == 200
    book = openpyxl.load_workbook(io.BytesIO(exported.content), data_only=True)
    rows = book["Indicadores por Equipamento"].values
    sheet = {k: v for uid, k, v in rows if uid == "U1"}
    for label, value in values.items():
        assert sheet[label] == pytest.approx(value)


@pytest.mark.parametrize("water", [0.0, 10.0])
def test_water_only_or_empty(water: float) -> None:
    feed = Stream(SizeGrid((500, 125)), (Species("A", 2.0),), np.zeros((3, 1)), water)
    params = DewateringScreen.example_params(3)
    params["rated_pulp_m3h"] = 5.0
    unit = DewateringScreen(DewateringScreen.Params(**params))
    values = unit.indicators({"feed": feed})
    assert values["Utilização hidráulica (%)"] == 20 * water
    assert "Utilização de sólidos (%)" not in values
    assert "Umidade prevista no oversize (%)" not in values
    assert len(unit.warnings({"feed": feed})) == int(water > 5)


@pytest.mark.parametrize("field", ["rated_solids_tph", "rated_pulp_m3h"])
def test_reject_negative_capacity(field: str) -> None:
    with pytest.raises(ValueError, match=field):
        IdealScreen.Params(**(IdealScreen.example_params(3) | {field: -1.0}))
