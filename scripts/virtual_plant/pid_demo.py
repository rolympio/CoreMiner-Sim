"""Malha fechada com controlador PI EXTERNO via OPC UA (cliente asyncua separado do runtime).

O controlador só enxerga o OPC UA: lê PV (instrumento com ruído/atraso) e escreve o SP do atuador
(alimentação de sólidos). Sintoniza por IMC com ganho/constante identificados em teste de degrau
em uma planta virtual idêntica. Gera relatório JSON + SVG em docs/virtual_plant/evidence/.
Exemplo SINTÉTICO — não validado com dados industriais reais.
"""

from __future__ import annotations

import asyncio
import json
import math
from pathlib import Path

from asyncua import Client, ua

from coreminer.example import example_project
from coreminer.virtual_plant import Settings, VirtualPlant
from coreminer.virtual_plant.protocols import NAMESPACE_URI
from coreminer.virtual_plant.session import PlantSession

OUT = Path(__file__).resolve().parents[2] / "docs" / "virtual_plant" / "evidence"
SP_TAG = "Feed.misturador.first.Solids.SP"
PV_TAG = "Stream.ciclone.overflow.solids_tph.PV"
TRUE_TAG = "Stream.ciclone.overflow.solids_tph.TRUE"
TIME_TAG = "Simulation.Time_s"
PORT = 48440
SETTINGS = Settings(
    step_s=0.5, actuator_tau_s=5, sensor_tau_s=2, sensor_noise_relative=0.005, seed=7
)


def identify() -> tuple[float, float]:
    """Ganho estático K (t/h por t/h) e constante aparente do processo (degrau no SP)."""
    plant = VirtualPlant(
        example_project(), Settings(**{**SETTINGS.__dict__, "sensor_noise_relative": 0})
    )
    base = plant.read("Stream.ciclone.overflow.solids_tph.TRUE")[1].value or 0.0
    plant.write(SP_TAG, 110)
    series = []
    for _ in range(400):
        plant.step()
        series.append(plant.read("Stream.ciclone.overflow.solids_tph.TRUE")[1].value or 0.0)
    final = series[-1]
    gain = (final - base) / 10.0
    target = base + 0.632 * (final - base)
    tau = next((i + 1 for i, v in enumerate(series) if v >= target), 50) * SETTINGS.step_s
    return gain, tau


async def control(gain: float, tau: float, sim_seconds: float) -> dict[str, list[float]]:
    lam = 2 * tau
    kc, ti = tau / (gain * lam), tau
    log: dict[str, list[float]] = {"t": [], "pv": [], "setpoint": [], "mv": [], "true": []}
    async with Client(f"opc.tcp://127.0.0.1:{PORT}/CoreMiner/VirtualPlant") as client:
        ns = await client.get_namespace_index(NAMESPACE_URI)
        node = lambda tag: client.get_node(ua.NodeId(tag, ns))  # noqa: E731
        pv0 = float(await node(TRUE_TAG).read_value())  # linha de base conhecida do operador
        mv0 = float(await node(SP_TAG).read_value())
        integral, last_t = 0.0, None
        while True:
            t = float(await node(TIME_TAG).read_value())
            if last_t is not None and t <= last_t:
                await asyncio.sleep(0.02)
                continue
            if t >= sim_seconds:
                break
            setpoint = pv0 if t < 60 else pv0 + 4.0 if t < 260 else pv0 + 1.0
            pv = float(await node(PV_TAG).read_value())
            dt = 0.0 if last_t is None else t - last_t
            error = setpoint - pv
            integral += error * dt
            mv = min(190.0, max(5.0, mv0 + kc * (error + integral / ti)))
            await node(SP_TAG).write_attribute(
                ua.AttributeIds.Value, ua.DataValue(ua.Variant(mv, ua.VariantType.Double))
            )
            true = float(await node(TRUE_TAG).read_value())  # só para o relatório; o PI usa PV
            for key, value in zip(
                ("t", "pv", "setpoint", "mv", "true"), (t, pv, setpoint, mv, true), strict=True
            ):
                log[key].append(value)
            last_t = t
    return log


def metrics(log: dict[str, list[float]]) -> dict[str, float]:
    t, pv, sp = log["t"], log["true"], log["setpoint"]  # métricas sobre o estado físico (sem ruído)
    window = [(a, b, c) for a, b, c in zip(t, pv, sp, strict=True) if 60 <= a < 260]
    final = window[-1][2]
    start = next(b for a, b, _ in window)
    step = final - start
    overshoot = max(0.0, max((b - final) for _, b, _ in window) / step * 100) if step else 0.0
    rise = next((a - 60 for a, b, _ in window if b >= start + 0.9 * step), math.nan)
    settle = next(
        (
            a - 60
            for k, (a, _, _) in enumerate(window)
            if all(abs(b - final) <= 0.05 * abs(step) + 0.05 for _, b, _ in window[k:])
        ),
        math.nan,
    )
    iae = sum(abs(c - b) * 0.5 for _, b, c in window)
    return {
        "rise_time_90_s": rise,
        "overshoot_percent": overshoot,
        "settling_5pct_s": settle,
        "iae": iae,
    }


def svg(log: dict[str, list[float]]) -> str:
    w, h = 720, 260
    t0, t1 = log["t"][0], log["t"][-1]
    lo = min(min(log["pv"]), min(log["setpoint"]))
    hi = max(max(log["pv"]), max(log["setpoint"]))
    span = (hi - lo) or 1

    def poly(values: list[float], color: str) -> str:
        pts = " ".join(
            f"{(a - t0) / (t1 - t0) * w:.1f},{h - 10 - (b - lo) / span * (h - 20):.1f}"
            for a, b in zip(log["t"], values, strict=True)
        )
        return f'<polyline fill="none" stroke="{color}" stroke-width="1.3" points="{pts}"/>'

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
        f'<rect width="{w}" height="{h}" fill="#0B2535"/>'
        + poly(log["setpoint"], "#D97732")
        + poly(log["pv"], "#008C83")
        + poly(log["true"], "#E6E8EA")
        + '<text x="8" y="16" fill="#E6E8EA" font-size="12">PI externo via OPC UA — laranja: setpoint, verde: PV medido, branco: estado físico '
        "(PLANTA VIRTUAL / SIMULADO)</text></svg>"
    )


def main() -> None:
    gain, tau = identify()
    plant = VirtualPlant(example_project(), SETTINGS)
    session = PlantSession(plant, ua=True, da=False, ua_port=PORT, speed=10)
    session.start()
    session.runtime.run()
    try:
        log = asyncio.run(control(gain, tau, 400.0))
    finally:
        session.stop()
    result = {
        "identified_gain": gain,
        "identified_tau_s": tau,
        "tuning": "IMC lambda=2*tau",
        "metrics": metrics(log),
        "warning": "Exemplo sintético; não validado com dados industriais reais.",
        "trend": log,
    }
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "pid-demo.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    (OUT / "pid-demo.svg").write_text(svg(log), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "trend"}, indent=1))


if __name__ == "__main__":
    main()
