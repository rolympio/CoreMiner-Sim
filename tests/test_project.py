from typing import Any

import pytest
from fastapi.testclient import TestClient

from coreminer.api import app
from coreminer.equipment import load_equipment_types
from coreminer.example import example_project
from coreminer.project import Project, simulate

client = TestClient(app, base_url="http://127.0.0.1")


def payload() -> dict[str, Any]:
    return example_project().model_dump()


def test_example_survives_a_json_round_trip_and_simulates() -> None:
    project = Project.model_validate_json(example_project().model_dump_json())
    result = simulate(project)
    products = [s for s in result.streams if s.is_product]
    assert [s.source.port for s in products] == ["overflow"]
    assert products[0].solids_tph == pytest.approx(100, abs=1e-5)
    assert products[0].water_tph == pytest.approx(240, abs=1e-5)
    assert products[0].p80_um is not None
    assert result.iterations > 0


@pytest.mark.parametrize("n_classes", [3, 6, 12])
def test_every_example_params_set_is_valid(n_classes: int) -> None:
    for cls in load_equipment_types().values():
        cls.Params.model_validate(cls.example_params(n_classes))


def test_api_lists_equipment_and_simulates() -> None:
    listed = {e["type"] for e in client.get("/api/equipment").json()}
    assert "grinding.ball_mill_pbm" in listed
    example = client.get("/api/projects/example").json()
    response = client.post("/api/simulate", json=example)
    assert response.status_code == 200
    assert response.json()["global_residual_tph"] < 1e-5


def test_example_params_endpoint() -> None:
    url = "/api/equipment/core.splitter/example"
    assert client.get(url, params={"n_classes": 6}).json() == {"fraction_to_first": 0.5}
    assert client.get(url, params={"n_classes": 1000}).status_code == 400


def _bad_params(p: dict[str, Any]) -> None:
    p["units"][1]["params"]["residence_h"] = -1


def _unknown_type(p: dict[str, Any]) -> None:
    p["units"][1]["type"] = "x.y"


def _duplicate_unit(p: dict[str, Any]) -> None:
    p["units"].append(p["units"][1])


def _duplicate_feed(p: dict[str, Any]) -> None:
    p["feeds"].append({**p["feeds"][0], "target": p["feeds"][0]["target"]})


def _bad_feed(p: dict[str, Any]) -> None:
    p["feeds"][0]["solids_tph"] = [[1.0]]


def _wrong_grid_for_mill(p: dict[str, Any]) -> None:
    p["units"][1]["params"] = load_equipment_types()["grinding.ball_mill_pbm"].example_params(4)


@pytest.mark.parametrize(
    ("change", "unit"),
    [
        (_bad_params, "moinho"),
        (_unknown_type, "moinho"),
        (_duplicate_unit, "moinho"),
        (_duplicate_feed, "misturador"),
        (_bad_feed, "misturador"),
        (_wrong_grid_for_mill, "moinho"),
    ],
)
def test_errors_point_to_the_offending_unit(change: Any, unit: str) -> None:
    project = payload()
    change(project)
    response = client.post("/api/simulate", json=project)
    assert response.status_code == 400, response.text
    assert response.json()["unit"] == unit


def test_unknown_field_in_project_file_is_rejected() -> None:
    assert client.post("/api/simulate", json={**payload(), "extra": 1}).status_code == 422


def test_validate_endpoint_fills_defaults_and_rejects_garbage() -> None:
    minimal = {k: v for k, v in payload().items() if k not in {"name", "format_version"}}
    assert client.post("/api/projects/validate", json=minimal).json()["format_version"] == 1
    assert client.post("/api/projects/validate", json={"units": 3}).status_code == 422


def test_example_pulp_densities_are_plausible_for_a_closed_circuit() -> None:
    percent = {
        (s.source.unit, s.source.port): s.solids_percent
        for s in simulate(example_project()).streams
    }
    for port, low, high in [
        (("moinho", "product"), 65, 82),
        (("caixa", "product"), 45, 65),
        (("ciclone", "underflow"), 70, 82),
        (("ciclone", "overflow"), 25, 40),
    ]:
        value = percent[port]
        assert value is not None
        assert low <= value <= high, (port, value)


def test_measurements_are_stored_but_do_not_change_results() -> None:
    project = payload()
    plain = client.post("/api/simulate", json=project).json()
    project["measurements"] = [
        {"source": {"unit": "ciclone", "port": "overflow"}, "passing_percent": [99, 98, 90, 70, 50]}
    ]
    assert client.post("/api/simulate", json=project).json() == plain
    project["measurements"][0]["passing_percent"] = [101]
    assert client.post("/api/simulate", json=project).status_code == 422


def test_warns_when_saved_model_version_differs_from_installed() -> None:
    project = example_project()
    project.units[1].model_version = "0"
    warnings = simulate(project).warnings
    assert any("versão do modelo mudou" in w and "v0" in w and "v1" in w for w in warnings)
    project.units[1].model_version = "1"
    assert simulate(project).warnings == []


@pytest.mark.parametrize("endpoint", ["/api/projects/validate", "/api/simulate"])
def test_unsupported_format_version_returns_clear_400(endpoint: str) -> None:
    future = {**payload(), "format_version": 2, "future_field": True}
    response = client.post(endpoint, json=future)
    assert response.status_code == 400
    message = response.json()["message"]
    assert "não suportada" in message
    assert "2" in message
    assert "1" in message


def test_unchanged_example_units_caches_shipped_examples() -> None:
    from coreminer.example import _shipped_params_by_type, unchanged_example_units

    _shipped_params_by_type.cache_clear()
    project = example_project()
    unchanged_example_units(project)
    unchanged_example_units(project)
    info = _shipped_params_by_type.cache_info()
    assert info.misses == 1
    assert info.hits >= 1
