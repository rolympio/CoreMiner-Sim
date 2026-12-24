"""Protocolo OPC DA real (COM/DCOM) e testes cruzados UA↔DA↔UI. Somente Windows.

Requer o build nativo (``native/opcda/build.ps1``) e os OPC Core Components instalados; sem
eles os testes são PULADOS (nunca marcados como aprovados). Registro COM é POR USUÁRIO (HKCU).
"""

from __future__ import annotations

import asyncio
import re
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from coreminer.example import example_project
from coreminer.virtual_plant import Settings, VirtualPlant
from coreminer.virtual_plant.session import PlantSession, discovery_file

ROOT = Path(__file__).resolve().parents[1] / "native" / "opcda"
BUILD = ROOT / ".build"
EXE = BUILD / "out" / "CoreMiner.OpcDa.exe"
CLIENTS = {b: BUILD / f"client-{b}" / "CoreMiner.OpcDa.TestClient.exe" for b in ("x64", "x86")}
SP = "Feed.misturador.first.Solids.SP"
ACT = "Feed.misturador.first.Solids.ACT"
UA_PORT = 48420


def _core_components_installed() -> bool:
    if sys.platform != "win32":
        return False
    import winreg

    try:
        winreg.CloseKey(
            winreg.OpenKey(
                winreg.HKEY_CLASSES_ROOT, r"Interface\{39C13A4D-011E-11D0-9675-0020AFD8ADB3}"
            )
        )
    except OSError:
        return False
    return True


pytestmark = pytest.mark.skipif(
    not (EXE.is_file() and CLIENTS["x64"].is_file() and _core_components_installed()),
    reason="requer Windows, build nativo (native/opcda/build.ps1) e OPC Core Components",
)


def _powershell(*args: str) -> None:
    subprocess.run(  # noqa: S603
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", *args],  # noqa: S607
        check=True,
        capture_output=True,
        timeout=60,
    )


@pytest.fixture(scope="module")
def registered() -> Iterator[None]:
    script = str(ROOT / "register-user.ps1")
    _powershell("-File", script, "-Exe", str(EXE))
    yield
    _powershell("-File", script, "-Exe", str(EXE), "-Unregister")


def client(bits: str, *args: str, timeout: int = 90) -> tuple[int, str]:
    done = subprocess.run(  # noqa: S603
        [str(CLIENTS[bits]), *args],
        capture_output=True,
        timeout=timeout,
        check=False,
    )
    return done.returncode, done.stdout.decode("utf-8", errors="replace")


@pytest.fixture
def plant_session(registered: None) -> Iterator[PlantSession]:
    plant = VirtualPlant(example_project(), Settings(step_s=0.5, sensor_noise_relative=0))
    session = PlantSession(plant, ua=False, da=True, da_exe=EXE, speed=2)
    session.start()
    session.runtime.run()
    yield session
    session.stop()


@pytest.mark.parametrize("bits", ["x64", "x86"])
def test_da_conformance_scenario_with_independent_rcw_client(
    plant_session: PlantSession, bits: str
) -> None:
    if not CLIENTS[bits].is_file():
        pytest.skip(f"cliente {bits} não compilado")
    code, out = client(bits, "scenario")
    assert "FAIL" not in out, out
    assert code == 0, out
    summary = re.search(r"RESUMO (\d+)/(\d+)", out)
    assert summary
    assert summary.group(1) == summary.group(2)
    assert int(summary.group(2)) >= 14


def test_da_write_reaches_runtime_ui_and_audit(plant_session: PlantSession) -> None:
    plant = plant_session.plant
    code, out = client("x64", "write", SP, "150")
    assert code == 0, out
    assert "write=0x00000000" in out
    assert plant.read(SP)[1].value == 150
    assert plant.write_log()[-1].source == "da"


def test_rejected_da_writes_do_not_touch_runtime(plant_session: PlantSession) -> None:
    plant = plant_session.plant
    _, out = client("x64", "write", SP, "9999")
    assert "write=0xC004000B" in out
    _, out = client("x64", "write", "Stream.ciclone.overflow.solids_tph.PV", "1")
    assert "write=0xC0040006" in out
    assert plant.read(SP)[1].value == 100
    assert plant.write_log() == []


ESCAPED = "Indicator.ciclone.Cv%20no%20underflow%20%28%25%29.TRUE"


def test_da_reads_percent_escaped_itemid_and_unknown_is_rejected(
    plant_session: PlantSession,
) -> None:
    code, out = client("x64", "read", ESCAPED)
    assert code == 0, out
    assert "quality=192" in out
    assert plant_session.plant.read(ESCAPED)[1].quality == "Good"
    code, out = client("x64", "read", "Indicator.ciclone.nao%20existe.TRUE")
    assert code == 2
    assert "0xC0040007" in out


def test_pause_freezes_time_and_da_reconnects(plant_session: PlantSession) -> None:
    runtime, plant = plant_session.runtime, plant_session.plant
    time.sleep(1.5)
    runtime.pause()
    frozen = plant.time_s
    time.sleep(1.0)
    assert plant.time_s == frozen
    _, first = client("x64", "read", ACT)
    runtime.run()
    time.sleep(1.5)
    assert plant.time_s > frozen
    _, second = client("x64", "read", ACT)  # nova conexão COM = desconexão/reconexão
    assert "quality=192" in first
    assert "quality=192" in second


def test_stop_leaves_no_orphans(registered: None) -> None:
    plant = VirtualPlant(example_project())
    session = PlantSession(plant, ua=False, da=True, da_exe=EXE)
    session.start()
    assert session.health()["da"] == "ready"
    assert discovery_file().is_file()
    session.stop()
    assert session.health()["da"] == "off"
    assert not discovery_file().exists()
    names = subprocess.run(
        ["tasklist", "/FI", "IMAGENAME eq CoreMiner.OpcDa.exe", "/FO", "CSV", "/NH"],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert "CoreMiner.OpcDa.exe" not in names


def test_cross_protocol_ua_to_da_and_da_to_ua(registered: None) -> None:
    pytest.importorskip("asyncua")
    from asyncua import Client, ua

    from coreminer.virtual_plant.opc_ua import NAMESPACE_URI

    plant = VirtualPlant(example_project(), Settings(step_s=0.5, sensor_noise_relative=0))
    session = PlantSession(plant, ua=True, da=True, da_exe=EXE, ua_port=UA_PORT, speed=2)
    session.start()
    session.runtime.run()

    async def ua_write_then_read(write: float | None) -> tuple[float, str]:
        async with Client(f"opc.tcp://127.0.0.1:{UA_PORT}/CoreMiner/VirtualPlant") as c:
            ns = await c.get_namespace_index(NAMESPACE_URI)
            node = c.get_node(ua.NodeId(SP, ns))
            if write is not None:
                await node.write_attribute(
                    ua.AttributeIds.Value, ua.DataValue(ua.Variant(write, ua.VariantType.Double))
                )
            await asyncio.sleep(0.5)
            return float(await node.read_value()), "ok"

    try:
        # UA -> DA -> UI
        asyncio.run(ua_write_then_read(135.0))
        _, out = client("x64", "read", SP)
        assert "value=135" in out
        assert plant.read(SP)[1].value == 135
        assert plant.write_log()[-1].source == "ua"
        # DA -> UA -> UI
        _, out = client("x64", "write", SP, "145")
        assert "write=0x00000000" in out
        value, _ = asyncio.run(ua_write_then_read(None))
        assert value == 145
        assert plant.read(SP)[1].value == 145
        assert plant.write_log()[-1].source == "da"
    finally:
        session.stop()
