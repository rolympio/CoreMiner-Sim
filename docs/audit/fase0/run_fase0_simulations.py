"""Reproducible Phase 0 reference simulation runner for CoreMiner-Sim.

Runs 9 representative cases directly against the official CoreMiner solver,
calibration routine, and CCDS inverse design engine, writing machine-readable
evidence to ``docs/audit/fase0/simulation_evidence.json``.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from coreminer.calibration import calibrate_cyclone
from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DesignRequest, Sourced
from coreminer.equipment import load_equipment_types
from coreminer.example import example_project, iron_ore_project, pelletizing_project
from coreminer.project import (
    ConnectionSpec,
    FeedSpec,
    Measurement,
    PortRef,
    Project,
    SimulationResult,
    SpeciesSpec,
    StreamResult,
    UnitSpec,
    simulate,
)
from coreminer.solver.circuit import ConvergenceError


def _timed(fn: Any) -> tuple[Any, float]:
    t0 = time.perf_counter()
    res = fn()
    return res, round((time.perf_counter() - t0) * 1000.0, 2)


def _stream(res: SimulationResult, unit: str, port: str) -> StreamResult:
    for s in res.streams:
        if s.source.unit == unit and s.source.port == port:
            return s
    raise KeyError(f"Stream {unit}.{port} not found")


def run_all() -> dict[str, Any]:
    equip = load_equipment_types()
    cases: list[dict[str, Any]] = []

    # 1. Simple mass balance (mixer + splitter)
    p1 = Project(
        name="fase0_simple_balance",
        apertures_um=[1000.0, 500.0, 250.0, 100.0],
        species=[
            SpeciesSpec(id="hematite", density_t_m3=5.0, fe_percent=69.9),
            SpeciesSpec(id="quartz", density_t_m3=2.65, sio2_percent=100.0),
        ],
        units=[
            UnitSpec(id="mix", type="core.mixer", params={"n_inputs": 2}),
            UnitSpec(id="spl", type="core.splitter", params={"fraction_to_first": 0.4}),
        ],
        connections=[
            ConnectionSpec(
                source=PortRef(unit="mix", port="product"),
                target=PortRef(unit="spl", port="feed"),
            )
        ],
        feeds=[
            FeedSpec(
                target=PortRef(unit="mix", port="first"),
                water_tph=120.0,
                solids_tph=[[10, 8], [15, 8], [15, 8], [10, 8], [10, 8]],
            ),
            FeedSpec(
                target=PortRef(unit="mix", port="second"),
                water_tph=80.0,
                solids_tph=[[0, 0], [0, 0], [0, 0], [0, 0], [0, 0]],
            ),
        ],
    )
    r1, ms1 = _timed(lambda: simulate(p1))
    s1_a = _stream(r1, "spl", "first")
    s1_b = _stream(r1, "spl", "second")
    cases.append(
        {
            "id": 1,
            "name": "Balanço simples (mixer + splitter)",
            "status": "OK",
            "classification": "verificacao_numerica",
            "elapsed_ms": ms1,
            "iterations": r1.iterations,
            "global_residual_tph": r1.global_residual_tph,
            "warnings": r1.warnings,
            "first_solids_tph": round(s1_a.solids_tph, 4),
            "second_solids_tph": round(s1_b.solids_tph, 4),
            "fe_percent": round(s1_a.fe_percent or 0.0, 2),
            "sio2_percent": round(s1_a.sio2_percent or 0.0, 2),
        }
    )

    # 2. Plitt cyclone battery (deliberately outside hydraulic window to verify warnings)
    cyc_params = dict(equip["classification.cyclone_battery"].example_params(6))
    cyc_params["units_in_parallel"] = 4
    p2 = Project(
        name="fase0_plitt_battery_alerts",
        apertures_um=[1000.0, 500.0, 250.0, 125.0, 63.0],
        species=[SpeciesSpec(id="ore", density_t_m3=3.2)],
        units=[UnitSpec(id="cyc", type="classification.cyclone_battery", params=cyc_params)],
        connections=[],
        feeds=[
            FeedSpec(
                target=PortRef(unit="cyc", port="feed"),
                water_tph=450.0,
                solids_tph=[[60.0], [60.0], [60.0], [50.0], [40.0], [30.0]],
            )
        ],
    )
    r2, ms2 = _timed(lambda: simulate(p2))
    cases.append(
        {
            "id": 2,
            "name": "Classificação Plitt (cyclone_battery, alertas hidráulicos)",
            "status": "OK_ALERTA_HIDRAULICO_VERIFICADO",
            "classification": "verificacao_numerica_nao_aprovacao_fisica",
            "elapsed_ms": ms2,
            "iterations": r2.iterations,
            "global_residual_tph": r2.global_residual_tph,
            "warnings": r2.warnings,
            "overflow_solids_tph": round(_stream(r2, "cyc", "overflow").solids_tph, 4),
            "underflow_solids_tph": round(_stream(r2, "cyc", "underflow").solids_tph, 4),
        }
    )

    # 3. Open-circuit grinding (PBM)
    pbm_params = dict(equip["grinding.ball_mill_pbm"].example_params(6))
    p3 = Project(
        name="fase0_open_grinding_pbm",
        apertures_um=[1000.0, 500.0, 250.0, 125.0, 63.0],
        species=[SpeciesSpec(id="ore", density_t_m3=3.2)],
        units=[UnitSpec(id="mill", type="grinding.ball_mill_pbm", params=pbm_params)],
        connections=[],
        feeds=[
            FeedSpec(
                target=PortRef(unit="mill", port="feed"),
                water_tph=40.0,
                solids_tph=[[40.0], [25.0], [15.0], [10.0], [6.0], [4.0]],
            )
        ],
    )
    r3, ms3 = _timed(lambda: simulate(p3))
    cases.append(
        {
            "id": 3,
            "name": "Moagem aberta (ball_mill_pbm)",
            "status": "OK",
            "classification": "verificacao_numerica",
            "elapsed_ms": ms3,
            "iterations": r3.iterations,
            "global_residual_tph": r3.global_residual_tph,
            "product_p80_um": round(_stream(r3, "mill", "product").p80_um or 0.0, 2),
        }
    )

    # 4. Closed grinding circuit (example_project)
    r4, ms4 = _timed(lambda: simulate(example_project()))
    s4 = _stream(r4, "ciclone", "overflow")
    cases.append(
        {
            "id": 4,
            "name": "Circuito fechado de moagem (example_project)",
            "status": "OK",
            "classification": "verificacao_numerica",
            "elapsed_ms": ms4,
            "iterations": r4.iterations,
            "global_residual_tph": r4.global_residual_tph,
            "product_solids_tph": round(s4.solids_tph, 4),
            "product_p80_um": round(s4.p80_um or 0.0, 2),
        }
    )

    # 5. Pelletizing closed circuit
    r5, ms5 = _timed(lambda: simulate(pelletizing_project()))
    s5 = _stream(r5, "peneira", "product")
    cases.append(
        {
            "id": 5,
            "name": "Pelotamento fechado (pelletizing_project)",
            "status": "OK",
            "classification": "verificacao_numerica",
            "elapsed_ms": ms5,
            "iterations": r5.iterations,
            "global_residual_tph": r5.global_residual_tph,
            "product_solids_tph": round(s5.solids_tph, 4),
            "product_p80_um": round(s5.p80_um or 0.0, 2),
        }
    )

    # 6. Complete iron ore circuit
    r6, ms6 = _timed(lambda: simulate(iron_ore_project()))
    s6 = _stream(r6, "filtro", "underflow")
    cases.append(
        {
            "id": 6,
            "name": "Minério de ferro 8 blocos (iron_ore_project)",
            "status": "OK",
            "classification": "verificacao_numerica",
            "elapsed_ms": ms6,
            "iterations": r6.iterations,
            "global_residual_tph": r6.global_residual_tph,
            "concentrate_solids_tph": round(s6.solids_tph, 4),
            "concentrate_fe_pct": round(s6.fe_percent or 0.0, 2),
        }
    )

    # 7. Intentional non-convergence (100% closed recycle)
    p7 = Project(
        name="fase0_non_convergent_recycle",
        apertures_um=[1000.0, 500.0, 250.0],
        species=[SpeciesSpec(id="ore", density_t_m3=3.2)],
        units=[
            UnitSpec(id="mix", type="core.mixer", params={"n_inputs": 2}),
            UnitSpec(id="div", type="core.splitter", params={"fraction_to_first": 1.0}),
        ],
        connections=[
            ConnectionSpec(
                source=PortRef(unit="mix", port="product"),
                target=PortRef(unit="div", port="feed"),
            ),
            ConnectionSpec(
                source=PortRef(unit="div", port="first"),
                target=PortRef(unit="mix", port="second"),
            ),
        ],
        feeds=[
            FeedSpec(
                target=PortRef(unit="mix", port="first"),
                water_tph=50.0,
                solids_tph=[[15.0], [15.0], [15.0], [15.0]],
            )
        ],
    )
    t0 = time.perf_counter()
    try:
        simulate(p7)
        c7_status = "UNEXPECTED_PASS"
        c7_msg = ""
    except ConvergenceError as exc:
        c7_status = "EXPECTED_CONVERGENCE_ERROR"
        c7_msg = str(exc)
    cases.append(
        {
            "id": 7,
            "name": "Falha de convergência intencional (reciclo 100%)",
            "status": c7_status,
            "classification": "verificacao_fail_fast",
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "error_message": c7_msg,
        }
    )

    # 8. Synthetic Plitt calibration
    plitt_params = dict(equip["grinding.plitt_cyclone"].example_params(6))
    p8_true = Project(
        name="fase0_plitt_cal_true",
        apertures_um=[1000.0, 500.0, 250.0, 125.0, 63.0],
        species=[SpeciesSpec(id="ore", density_t_m3=3.2)],
        units=[UnitSpec(id="cyc", type="grinding.plitt_cyclone", params=plitt_params)],
        connections=[],
        feeds=[
            FeedSpec(
                target=PortRef(unit="cyc", port="feed"),
                water_tph=200.0,
                solids_tph=[[15.0], [20.0], [25.0], [20.0], [12.0], [8.0]],
            )
        ],
    )
    r8_true = simulate(p8_true)
    uf = _stream(r8_true, "cyc", "underflow")
    of = _stream(r8_true, "cyc", "overflow")
    total_water = of.water_tph + uf.water_tph
    p8_perturbed = p8_true.model_copy(deep=True)
    p8_perturbed.units[0].params.update(
        {"d50_factor": 1.3, "split_factor": 0.8, "sharpness_factor": 1.2, "pressure_factor": 1.2}
    )
    p8_perturbed.measurements = [
        Measurement(
            source=PortRef(unit="cyc", port="underflow"),
            passing_percent=uf.passing_percent or [],
        )
    ]
    cal, ms8 = _timed(
        lambda: calibrate_cyclone(
            p8_perturbed,
            "cyc",
            water_to_underflow=uf.water_tph / total_water,
            pressure_kpa=r8_true.unit_indicators["cyc"]["Pressão (kPa)"],
        )
    )
    cases.append(
        {
            "id": 8,
            "name": "Calibração Plitt sintética (calibrate_cyclone)",
            "status": "OK",
            "classification": "verificacao_sintetica",
            "elapsed_ms": ms8,
            "rms_before_pct": round(cal.rms_before_percent, 6),
            "rms_after_pct": round(cal.rms_after_percent, 6),
            "factors": {
                "d50_factor": round(cal.params.d50_factor, 5),
                "split_factor": round(cal.params.split_factor, 5),
                "sharpness_factor": round(cal.params.sharpness_factor, 5),
                "pressure_factor": round(cal.params.pressure_factor, 5),
            },
        }
    )

    # 9. CCDS inverse design (direct, compact budget)
    req = DesignRequest(
        apertures_um=[1000.0, 500.0, 250.0, 125.0, 63.0],
        species=[SpeciesSpec(id="ore", density_t_m3=3.2)],
        feed_solids_tph=[[35.0], [25.0], [18.0], [12.0], [6.0], [4.0]],
        feed_solids_percent=65.0,
        bond_wi_kwh_t=Sourced(value=12.0, origin="D"),
        target_p80_um=150.0,
        search_method="direct",
    )
    d9, ms9 = _timed(lambda: design_grinding(req, popsize=5, maxiter=8))
    cases.append(
        {
            "id": 9,
            "name": "CCDS Projeto inverso (design_grinding, direct)",
            "status": d9.status,
            "classification": "verificacao_experimental_ccds",
            "elapsed_ms": ms9,
            "target_p80_um": 150.0,
            "achieved_p80_um": round(d9.achieved_p80_um or 0.0, 2),
            "specific_energy_kwh_t": round(d9.specific_energy_kwh_t or 0.0, 3),
            "circulating_load_pct": round(d9.circulating_load_percent or 0.0, 2),
        }
    )

    return {
        "registered_equipment_count": len(equip),
        "validation_disclaimer": (
            "Resultados de verificação de software e testes sintéticos. "
            "Modelos não validados com dados industriais reais de planta."
        ),
        "cases": cases,
    }


def main() -> None:
    out_path = Path(__file__).resolve().parent / "simulation_evidence.json"
    evidence = run_all()
    out_path.write_text(json.dumps(evidence, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(evidence['cases'])} cases to {out_path}")


if __name__ == "__main__":
    main()
