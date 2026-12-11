from typing import Any

import pytest
from fastapi.testclient import TestClient

from coreminer.api import app
from coreminer.equipment import load_equipment_types
from coreminer.example import example_project
from coreminer.project import Project, simulate

client = TestClient(app, base_url="http://127.0.0.1")


def plitt_project(**factors: float) -> dict[str, Any]:
    project = example_project().model_dump()
    cyclone = project["units"][2]
    cyclone["type"] = "grinding.plitt_cyclone"
    cyclone["params"] = {
        **load_equipment_types()["grinding.plitt_cyclone"].example_params(6),
        **factors,
    }
    # Vazões compatíveis com um único ciclone de 25 cm.
    for feed in project["feeds"]:
        feed["solids_tph"] = [[v / 10 for v in row] for row in feed["solids_tph"]]
        feed["water_tph"] /= 10
    return project


def measured_from(project: dict[str, Any]) -> tuple[list[float], float]:
    """Medição sintética: o underflow de um circuito aberto com os fatores verdadeiros."""
    streams = {
        (s.source.unit, s.source.port): s for s in simulate(Project.model_validate(project)).streams
    }
    under = streams["ciclone", "underflow"]
    feed = streams["caixa", "product"]
    assert under.passing_percent is not None
    return under.passing_percent, under.water_tph / feed.water_tph


def open_circuit(project: dict[str, Any]) -> dict[str, Any]:
    project["connections"] = [
        c for c in project["connections"] if c["source"]["port"] != "underflow"
    ]
    project["feeds"].append(
        {
            "target": {"unit": "misturador", "port": "second"},
            "solids_tph": [[0]] * 6,
            "water_tph": 0,
        }
    )
    return project


def request(project: dict[str, Any], unit: str = "ciclone") -> Any:
    return client.post(
        "/api/calibrate/plitt",
        json={"project": project, "unit": unit, "water_to_underflow": water},
    )


water = 0.3


def test_recovers_known_factors_from_synthetic_measurement() -> None:
    global water
    truth = open_circuit(plitt_project(d50_factor=1.4, split_factor=0.9, sharpness_factor=1.1))
    passing, water = measured_from(truth)
    project = open_circuit(plitt_project())
    project["measurements"] = [
        {"source": {"unit": "ciclone", "port": "underflow"}, "passing_percent": passing}
    ]
    body = request(project).json()
    assert body["params"]["d50_factor"] == pytest.approx(1.4, rel=1e-2)
    assert body["rms_after_percent"] < 0.1 < body["rms_before_percent"]


@pytest.mark.parametrize(
    ("unit", "passing", "message"),
    [
        ("moinho", [90, 70, 50, 30, 10], "apenas"),
        ("ciclone", None, "informe"),
        ("ciclone", [10, 20, 30, 40, 50], "diminuir"),
    ],
)
def test_explains_what_is_missing(unit: str, passing: list[float] | None, message: str) -> None:
    project = plitt_project()
    if passing:
        project["measurements"] = [
            {"source": {"unit": "ciclone", "port": "underflow"}, "passing_percent": passing}
        ]
    response = request(project, unit)
    assert response.status_code == 400
    assert message in response.json()["message"]


def battery_project(units_in_parallel: int = 6, **factors: float) -> dict[str, Any]:
    project = open_circuit(example_project().model_dump())
    cyclone = project["units"][2]
    cyclone["type"] = "classification.cyclone_battery"
    cyclone["params"] = {
        **load_equipment_types()["classification.cyclone_battery"].example_params(6),
        "units_in_parallel": units_in_parallel,
        **factors,
    }
    return project


def test_calibrates_cyclone_battery_and_recovers_f1_to_f4() -> None:
    truth = battery_project(
        units_in_parallel=6,
        d50_factor=1.35,
        split_factor=0.85,
        sharpness_factor=1.15,
        pressure_factor=1.25,
    )
    sim = simulate(Project.model_validate(truth))
    streams = {(s.source.unit, s.source.port): s for s in sim.streams}
    under = streams["ciclone", "underflow"]
    feed = streams["caixa", "product"]
    assert under.passing_percent is not None
    water_split = under.water_tph / feed.water_tph
    pressure_kpa = sim.unit_indicators["ciclone"]["Pressão (kPa)"]

    project = battery_project(units_in_parallel=6)
    project["measurements"] = [
        {
            "source": {"unit": "ciclone", "port": "underflow"},
            "passing_percent": under.passing_percent,
        }
    ]
    response = client.post(
        "/api/calibrate/plitt",
        json={
            "project": project,
            "unit": "ciclone",
            "water_to_underflow": water_split,
            "pressure_kpa": pressure_kpa,
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["params"]["units_in_parallel"] == 6
    assert body["params"]["d50_factor"] == pytest.approx(1.35, rel=1e-2)
    assert body["params"]["split_factor"] == pytest.approx(0.85, rel=1e-2)
    assert body["params"]["sharpness_factor"] == pytest.approx(1.15, rel=1e-2)
    assert body["params"]["pressure_factor"] == pytest.approx(1.25, rel=1e-2)
    assert body["rms_after_percent"] < 0.1 < body["rms_before_percent"]
    assert body["warning"] == ""


def test_calibration_rejects_nonpositive_pressure() -> None:
    project = plitt_project()
    response = client.post(
        "/api/calibrate/plitt",
        json={"project": project, "unit": "ciclone", "water_to_underflow": 0.3, "pressure_kpa": 0},
    )
    assert response.status_code == 422
