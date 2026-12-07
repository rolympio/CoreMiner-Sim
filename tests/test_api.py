import json
from pathlib import Path

from fastapi.testclient import TestClient

from coreminer.api import app

client = TestClient(app, base_url="http://127.0.0.1")


def test_health() -> None:
    assert client.get("/api/health").json() == {"status": "ok", "version": app.version}


def test_rejects_foreign_host() -> None:
    assert client.get("/api/health", headers={"host": "evil.example"}).status_code == 400


def test_committed_openapi_contract_is_current() -> None:
    contract = Path(__file__).parent.parent / "web" / "openapi.json"
    # Falhou? Rode: npm --prefix web run gen:api
    assert json.loads(contract.read_text(encoding="utf-8")) == app.openapi()
