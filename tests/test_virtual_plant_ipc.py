import json
import urllib.error
import urllib.request
from collections.abc import Iterator
from typing import Any

import pytest

from coreminer.example import example_project
from coreminer.virtual_plant import Runtime, VirtualPlant
from coreminer.virtual_plant.ipc import IpcServer

SP = "Feed.misturador.first.Solids.SP"


@pytest.fixture
def ipc() -> Iterator[tuple[IpcServer, VirtualPlant]]:
    plant = VirtualPlant(example_project())
    server = IpcServer(Runtime(plant))
    server.start()
    yield server, plant
    server.stop()


def call(
    server: IpcServer,
    path: str,
    body: dict[str, Any] | None = None,
    token: str | None = "",
    headers: dict[str, str] | None = None,
) -> tuple[int, dict[str, Any]]:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(server.url + path, data=data, method="POST" if data else "GET")  # noqa: S310
    if token is not None:
        request.add_header("Authorization", f"Bearer {token or server.token}")
    for key, value in (headers or {}).items():
        request.add_header(key, value)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:  # noqa: S310
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def test_requires_token(ipc: tuple[IpcServer, VirtualPlant]) -> None:
    server, _ = ipc
    assert call(server, "/v1/snapshot", token=None)[0] == 401
    assert call(server, "/v1/snapshot", token="errado")[0] == 401  # noqa: S106
    assert call(server, "/v1/snapshot")[0] == 200


def test_rejects_foreign_origin_and_unknown_route(ipc: tuple[IpcServer, VirtualPlant]) -> None:
    server, _ = ipc
    assert call(server, "/v1/status", headers={"Origin": "http://evil.example"})[0] == 403
    assert call(server, "/")[0] == 404  # nunca serve página nem token


def test_snapshot_never_exposes_token(ipc: tuple[IpcServer, VirtualPlant]) -> None:
    server, _ = ipc
    _, body = call(server, "/v1/snapshot")
    assert server.token not in json.dumps(body)
    assert body["contract"] == 1


def test_write_valid_readonly_and_invalid(ipc: tuple[IpcServer, VirtualPlant]) -> None:
    server, plant = ipc
    assert call(server, "/v1/write", {"id": SP, "value": 130})[0] == 200
    assert plant.write_log()[-1].source == "da"
    status, body = call(
        server, "/v1/write", {"id": "Stream.ciclone.overflow.solids_tph.PV", "value": 1}
    )
    assert status == 403
    assert body["code"] == "not_writable"
    assert call(server, "/v1/write", {"id": SP, "value": 9999})[0] == 400
    assert call(server, "/v1/write", {"id": SP})[0] == 400
    assert call(server, "/v1/write", {"id": SP, "value": "x"})[0] == 400
    assert plant.read(SP)[1].value == 130
