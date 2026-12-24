import socket

import pytest

from coreminer.example import example_project
from coreminer.virtual_plant import VirtualPlant
from coreminer.virtual_plant.session import PlantSession, SessionError


def test_engine_only_session_lifecycle() -> None:
    session = PlantSession(VirtualPlant(example_project()), ua=False, da=False)
    session.start()
    try:
        session.runtime.run()
        assert session.runtime.protocols == "Somente motor temporal"
        assert session.health() == {"ua": "off", "da": "off"}
    finally:
        session.stop()
    assert not session.started


def test_ua_session_start_stop_releases_port() -> None:
    pytest.importorskip("asyncua")
    session = PlantSession(VirtualPlant(example_project()), ua=True, da=False, ua_port=48410)
    session.start()
    assert session.health()["ua"] == "ready"
    session.stop()
    assert session.health()["ua"] == "off"
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 48410))


def test_dual_start_aborts_cleanly_when_da_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    pytest.importorskip("asyncua")
    monkeypatch.delenv("COREMINER_DA_EXE", raising=False)
    monkeypatch.setattr("coreminer.virtual_plant.session.find_da_exe", lambda: None)
    session = PlantSession(VirtualPlant(example_project()), ua=True, da=True, ua_port=48411)
    with pytest.raises(SessionError, match="nenhum servidor ficou ativo"):
        session.start()
    assert not session.started
    with socket.socket() as probe:  # UA já levantado foi derrubado: sem porta órfã
        probe.bind(("127.0.0.1", 48411))
