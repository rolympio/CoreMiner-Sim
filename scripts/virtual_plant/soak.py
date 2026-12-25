"""Soak test da Planta Virtual: UA+DA simultâneos por N minutos, com leituras periódicas.

Uso (Windows, build nativo e registro HKCU feitos): uv run python scripts/virtual_plant/soak.py --minutes 135
Mede: tempo simulado x relógio, overruns, qualidade, latência de leitura DA/UA e memória.
Escreve o relatório JSON em docs/virtual_plant/evidence/.
"""

from __future__ import annotations

import argparse
import asyncio
import ctypes
import json
import subprocess
import time
from datetime import UTC, datetime
from pathlib import Path

from asyncua import Client, ua

from coreminer.example import example_project
from coreminer.virtual_plant import Settings, VirtualPlant
from coreminer.virtual_plant.protocols import NAMESPACE_URI
from coreminer.virtual_plant.session import PlantSession

ROOT = Path(__file__).resolve().parents[2]
EXE = ROOT / "native" / "opcda" / ".build" / "out" / "CoreMiner.OpcDa.exe"
CLIENT = ROOT / "native" / "opcda" / ".build" / "client-x64" / "CoreMiner.OpcDa.TestClient.exe"
ACT = "Feed.misturador.first.Solids.ACT"
PORT = 48430


def rss_mb(image: str) -> float | None:
    out = (
        subprocess.run(
            ["tasklist", "/FI", f"IMAGENAME eq {image}", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            check=False,
        )
        .stdout.strip()
        .splitlines()
    )
    for line in out:
        cells = [c.strip('"') for c in line.split('","')]
        if len(cells) >= 5 and cells[0].strip('"') == image:
            digits = "".join(ch for ch in cells[4] if ch.isdigit())
            return int(digits) / 1024 if digits else None
    return None


async def ua_read() -> tuple[float, float]:
    async with Client(f"opc.tcp://127.0.0.1:{PORT}/CoreMiner/VirtualPlant") as client:
        ns = await client.get_namespace_index(NAMESPACE_URI)
        node = client.get_node(ua.NodeId(ACT, ns))
        started = time.perf_counter()
        value = await node.read_value()
        return float(value), (time.perf_counter() - started) * 1000


def da_read() -> tuple[float | None, str, float]:
    started = time.perf_counter()
    out = subprocess.run(
        [str(CLIENT), "read", ACT], capture_output=True, text=True, timeout=60, check=False
    ).stdout
    latency = (time.perf_counter() - started) * 1000
    value = quality = None
    for part in out.split():
        if part.startswith("value="):
            value = float(part[6:])
        if part.startswith("quality="):
            quality = part[8:]
    return value, quality or "?", latency


def main() -> int:
    # Evita suspensão do host durante o teste (vale só enquanto o processo vive).
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # CONTINUOUS|SYSTEM_REQUIRED
    parser = argparse.ArgumentParser()
    parser.add_argument("--minutes", type=float, default=135)
    parser.add_argument("--every", type=float, default=30)
    args = parser.parse_args()
    plant = VirtualPlant(example_project(), Settings(step_s=1.0, sensor_noise_relative=0.01))
    session = PlantSession(plant, ua=True, da=True, ua_port=PORT, speed=10, da_exe=EXE)
    session.start()
    session.runtime.run()
    wall0, samples, bad = time.monotonic(), [], 0
    try:
        while (time.monotonic() - wall0) / 60 < args.minutes:
            time.sleep(args.every)
            da_value, da_quality, da_ms = da_read()
            ua_value, ua_ms = asyncio.run(ua_read())
            health = session.health()
            status = session.runtime.status()
            if da_quality != "192" or health != {"ua": "ready", "da": "ready"}:
                bad += 1
            samples.append(
                {
                    "wall_min": round((time.monotonic() - wall0) / 60, 2),
                    "sim_time_s": status["sim_time_s"],
                    "overruns": status["overruns"],
                    "max_step_ms": status["max_step_ms"],
                    "da_value": da_value,
                    "da_quality": da_quality,
                    "da_ms": round(da_ms, 1),
                    "ua_value": ua_value,
                    "ua_ms": round(ua_ms, 1),
                    "python_mb": rss_mb("python.exe"),
                    "da_mb": rss_mb("CoreMiner.OpcDa.exe"),
                    "health": health,
                }
            )
            print(json.dumps(samples[-1]), flush=True)
    finally:
        session.stop()
    wall = time.monotonic() - wall0
    report = {
        "generated": datetime.now(UTC).isoformat(),
        "wall_s": round(wall, 1),
        "sim_s": plant.time_s,
        "speed_target": 10,
        "sim_per_wall": round(plant.time_s / wall, 3),
        "overruns": session.runtime.overruns,
        "bad_samples": bad,
        "samples": samples,
    }
    out = ROOT / "docs" / "virtual_plant" / "evidence" / "soak-ua-da.json"
    out.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("RELATORIO", out)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
