import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from coreminer.api import app
from coreminer.example import example_project
from coreminer.virtual_plant.service import SERVICE

client = TestClient(app, base_url="http://127.0.0.1")
SP = "Feed.misturador.first.Solids.SP"
CONFIG = {"ua": False, "da": False, "settings": {"step_s": 0.5, "sensor_noise_relative": 0}}


@pytest.fixture(autouse=True)
def clean() -> Iterator[None]:
    SERVICE.shutdown()
    yield
    SERVICE.shutdown()


def start() -> dict[str, object]:
    body = {"project": json.loads(example_project().model_dump_json()), "config": CONFIG}
    response = client.post("/api/virtual-plant/session", json=body)
    assert response.status_code == 200, response.text
    return response.json()  # type: ignore[no-any-return]


def test_requires_session_before_use() -> None:
    assert client.get("/api/virtual-plant/status").json()["active"] is False
    assert client.get("/api/virtual-plant/tags").status_code == 400
    assert client.post("/api/virtual-plant/control", json={"action": "run"}).status_code == 400


def test_session_lifecycle_control_and_banner() -> None:
    status = start()
    assert status["banner"] == "PLANTA VIRTUAL / SIMULADO"
    assert "Não validado" in str(status["warning"])
    assert status["running"] is False
    stepped = client.post("/api/virtual-plant/control", json={"action": "step"}).json()
    assert stepped["sim_time_s"] == 0.5
    run = client.post("/api/virtual-plant/control", json={"action": "run", "speed": 10}).json()
    assert run["running"] is True
    assert run["speed"] == 10
    paused = client.post("/api/virtual-plant/control", json={"action": "pause"}).json()
    assert paused["running"] is False
    reset = client.post("/api/virtual-plant/control", json={"action": "reset"}).json()
    assert reset["sim_time_s"] == 0
    stopped = client.post("/api/virtual-plant/control", json={"action": "stop"}).json()
    assert stopped["active"] is False


def test_invalid_control_payloads_rejected() -> None:
    start()
    assert client.post("/api/virtual-plant/control", json={"action": "explode"}).status_code == 422
    assert (
        client.post("/api/virtual-plant/control", json={"action": "run", "speed": 99}).status_code
        == 422
    )


def test_tag_table_search_filters_and_protocol_ids() -> None:
    start()
    rows = client.get("/api/virtual-plant/tags").json()
    assert len(rows) > 20
    sp = next(r for r in rows if r["id"] == SP)
    assert sp["writable"] is True
    assert sp["ua_nodeid"] == f"ns=2;s={SP}"
    assert sp["da_itemid"] == SP
    assert sp["quality"] == "Good"
    only_sp = client.get("/api/virtual-plant/tags", params={"q": "solids.sp"}).json()
    assert {r["id"] for r in only_sp} >= {SP}
    writable = client.get("/api/virtual-plant/tags", params={"writable": True}).json()
    assert writable
    assert all(r["writable"] for r in writable)
    assert {
        r["group"] for r in client.get("/api/virtual-plant/tags", params={"group": "Feed"}).json()
    } == {"Feed"}


def test_write_valid_invalid_and_readonly_with_audit() -> None:
    start()
    ok = client.post("/api/virtual-plant/write", json={"id": SP, "value": 130})
    assert ok.status_code == 200
    assert (
        client.post("/api/virtual-plant/write", json={"id": SP, "value": 9999}).status_code == 400
    )
    assert (
        client.post(
            "/api/virtual-plant/write", json={"id": "Simulation.Time_s", "value": 1}
        ).status_code
        == 403
    )
    assert client.post("/api/virtual-plant/write", json={"id": SP, "value": "x"}).status_code == 422
    log = client.get("/api/virtual-plant/writes").json()
    assert [(r["tag"], r["value"], r["source"]) for r in log] == [(SP, 130, "ui")]


def test_history_and_csv_exports_carry_banner() -> None:
    start()
    for _ in range(4):
        client.post("/api/virtual-plant/control", json={"action": "step"})
    history = client.get(
        "/api/virtual-plant/history", params={"tags": [SP.replace("SP", "ACT")]}
    ).json()
    assert len(history["time_s"]) >= 4
    assert history["time_s"] == sorted(history["time_s"])
    snapshot = client.get("/api/virtual-plant/export.csv")
    assert snapshot.headers["content-type"].startswith("text/csv")
    assert "PLANTA VIRTUAL / SIMULADO" in snapshot.text.splitlines()[0]
    assert SP in snapshot.text
    series = client.get("/api/virtual-plant/export.csv", params={"history": True, "tags": [SP]})
    assert series.text.splitlines()[1] == f"sim_time_s,{SP}"


def test_user_models_blocked_in_virtual_plant() -> None:
    project = json.loads(example_project().model_dump_json())
    project["units"][0]["type"] = "usuario.unsafe"
    response = client.post(
        "/api/virtual-plant/session", json={"project": project, "config": CONFIG}
    )
    assert response.status_code in {400, 422}
    assert client.get("/api/virtual-plant/status").json()["active"] is False


def test_config_rejects_unknown_fields_and_lan_style_values() -> None:
    body = {
        "project": json.loads(example_project().model_dump_json()),
        "config": {"host": "0.0.0.0"},  # noqa: S104,
    }
    assert client.post("/api/virtual-plant/session", json=body).status_code == 422
