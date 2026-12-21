"""Catálogo completo das 21 demonstrações reproduzíveis do CoreMiner AI Integration.

Cada demonstração executa EXCLUSIVAMENTE o núcleo oficial do CoreMiner-Sim
(nunca simula funcionalidades inexistentes), registrando: dados originais,
hipóteses, modelo matemático utilizado, resultado esperado, resultado obtido,
tolerância e comando de reprodução.
"""

from __future__ import annotations

import base64
import importlib.util
import io
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import openpyxl
from fastapi.testclient import TestClient

import coreminer
from coreminer.api import app
from coreminer.calibration import calibrate_cyclone
from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DesignRequest, Sourced
from coreminer.equipment import load_equipment_types
from coreminer.example import example_project, iron_ore_project
from coreminer.importers import import_psd_dataset, regrid_passing_to_classes
from coreminer.mapping import Mapping, inspect_sheet, read_mapped
from coreminer.mcp_server import VALIDATION_NOTICE, handle_jsonrpc_message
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
from coreminer.spreadsheet import to_csv, to_xlsx
from coreminer.template import build_template

_EQUIP = load_equipment_types()


def _stream(res: SimulationResult, unit: str, port: str) -> StreamResult:
    for s in res.streams:
        if s.source.unit == unit and s.source.port == port:
            return s
    raise KeyError(f"Corrente {unit}.{port} não encontrada")


def _demo_result(
    *,
    demo_id: int,
    slug: str,
    title: str,
    input_summary: dict[str, Any],
    hypotheses: list[str],
    model_used: str,
    expected: dict[str, Any],
    actual: dict[str, Any],
    tolerance: str,
    passed: bool,
) -> dict[str, Any]:
    return {
        "id": demo_id,
        "slug": slug,
        "title": title,
        "input_summary": input_summary,
        "hypotheses": hypotheses,
        "model_used": model_used,
        "expected": expected,
        "actual": actual,
        "tolerance": tolerance,
        "passed": passed,
        "reproduce_cmd": f"uv run python examples/ai/run_all_demos.py --only {demo_id}",
        "validation_notice": VALIDATION_NOTICE,
    }


def demo_01() -> dict[str, Any]:
    path = Path(__file__).resolve().parent / "demo_01_messy_spreadsheet_e2e.py"
    spec = importlib.util.spec_from_file_location("demo_01_mod", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("Resultado obrigatório ausente na demonstração (spec, spec.loader).")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    out = mod.run_demo()
    passed = (
        "SUSPICIOUS_TEXT_IN_CELL" in out["security_warnings_detected"]
        and out["global_residual_tph"] < 1e-8
        and out["xlsx_report_bytes"] > 1000
    )
    return _demo_result(
        demo_id=1,
        slug="messy_excel_e2e",
        title="Planilha Excel desorganizada ponta a ponta",
        input_summary={"format": "xlsx", "noise_rows": 3, "prompt_injection_injected": True},
        hypotheses=["Origem sintética; prompt injection tratado como dado não confiável."],
        model_used="importers + grinding.ball_mill_pbm + grinding.plitt_cyclone (Wegstein)",
        expected={"security_flag": "SUSPICIOUS_TEXT_IN_CELL", "residual_tph_lt": 1e-8},
        actual={
            "security_warnings": out["security_warnings_detected"],
            "feed_p80_um": out["imported_feed_p80_um"],
            "product_p80_um": out["product_p80_um"],
            "global_residual_tph": out["global_residual_tph"],
            "xlsx_bytes": out["xlsx_report_bytes"],
        },
        tolerance="residual < 1e-8 t/h",
        passed=passed,
    )


def demo_02() -> dict[str, Any]:
    apertures = [1000.0, 500.0, 250.0, 125.0, 63.0]
    passing = [95.0, 75.0, 48.0, 24.0, 10.0]
    classes_tph, _ = regrid_passing_to_classes(
        apertures, passing, [800.0, 400.0, 200.0, 100.0], 100.0
    )
    total = sum(classes_tph)
    passed = abs(total - 100.0) < 1e-9 and len(classes_tph) == 5
    return _demo_result(
        demo_id=2,
        slug="psd_analysis",
        title="Distribuição granulométrica e re-malha log-linear",
        input_summary={
            "source_apertures_um": apertures,
            "passing_pct": passing,
            "total_tph": 100.0,
        },
        hypotheses=["Interpolação log-linear monotônica sem extrapolação."],
        model_used="coreminer.importers.regrid_passing_to_classes",
        expected={"sum_tph": 100.0, "target_classes": 5},
        actual={"sum_tph": round(total, 12), "classes_tph": [round(x, 4) for x in classes_tph]},
        tolerance="|sum - 100.0| < 1e-9 t/h",
        passed=passed,
    )


def demo_03() -> dict[str, Any]:
    csv_raw = b"Malha (mm);Retido (kg/h)\n1,0;20000\n0,5;35000\n0,25;25000\nFundo;20000\n"
    imp = import_psd_dataset(
        csv_raw,
        "unidades_ptbr.csv",
        size_col=1,
        value_col=2,
        first_data_row=2,
        size_unit="mm",
        distribution_kind="solids_kgh",
    )
    passed = (
        abs((imp.total_solids_tph or 0.0) - 100.0) < 1e-9
        and imp.source_apertures_um == [1000.0, 500.0, 250.0]
        and abs(sum(imp.solids_by_class_tph or []) - 100.0) < 1e-9
    )
    return _demo_result(
        demo_id=3,
        slug="unit_conversion",
        title="Conversão de unidades industriais (mm→µm, kg/h→t/h + Fundo)",
        input_summary={"size_unit": "mm", "flow_unit": "kg/h", "has_pan_row": True},
        hypotheses=["1 mm = 1000 µm; 1000 kg/h = 1 t/h; fração Fundo preservada."],
        model_used="coreminer.importers.import_psd_dataset",
        expected={"apertures_um": [1000.0, 500.0, 250.0], "total_solids_tph": 100.0},
        actual={
            "apertures_um": imp.source_apertures_um,
            "total_solids_tph": imp.total_solids_tph,
            "classes_tph": imp.solids_by_class_tph,
        },
        tolerance="|total - 100.0| < 1e-9 t/h",
        passed=passed,
    )


def demo_04() -> dict[str, Any]:
    from coreminer.importers import validate_psd_values

    csv_raw = b"Malha (mm);Passante (%)\n1,0;95,0\n0,5;98,0\n0,1;\n"
    missing_total_err = ""
    try:
        import_psd_dataset(
            csv_raw,
            "incompleto.csv",
            size_col=1,
            value_col=2,
            first_data_row=2,
            size_unit="mm",
            distribution_kind="cumulative_passing_pct",
        )
    except ValueError as exc:
        missing_total_err = str(exc)
    issues = validate_psd_values(
        [1000.0, 500.0, 100.0], [95.0, 98.0, 15.0], location="incompleto.csv"
    )
    codes = {issue.code for issue in issues}
    passed = "NON_MONOTONIC_PASSING" in codes and "total_solids_tph" in missing_total_err
    return _demo_result(
        demo_id=4,
        slug="incomplete_data",
        title="Detecção de dados incompletos e PSD inconsistente",
        input_summary={"missing_total_tph": True, "non_monotonic_pair": [95.0, 98.0]},
        hypotheses=["Dados ausentes nunca são inventados; não-monotonicidade gera erro explícito."],
        model_used="coreminer.importers.import_psd_dataset + validate_psd_values",
        expected={"error_code": "NON_MONOTONIC_PASSING", "refuses_missing_total_tph": True},
        actual={"issue_codes": sorted(codes), "missing_total_error": missing_total_err},
        tolerance="Exato (boolean)",
        passed=passed,
    )


def demo_05() -> dict[str, Any]:
    proj = Project(
        name="demo_05_balanco",
        apertures_um=[1000.0, 500.0, 250.0],
        species=[
            SpeciesSpec(id="hematita", density_t_m3=5.0, fe_percent=69.9),
            SpeciesSpec(id="quartzo", density_t_m3=2.65, sio2_percent=100.0),
        ],
        units=[
            UnitSpec(id="mix", type="core.mixer", params={"n_inputs": 2}),
            UnitSpec(id="div", type="core.splitter", params={"fraction_to_first": 0.35}),
        ],
        connections=[
            ConnectionSpec(
                source=PortRef(unit="mix", port="product"), target=PortRef(unit="div", port="feed")
            )
        ],
        feeds=[
            FeedSpec(
                target=PortRef(unit="mix", port="first"),
                water_tph=100.0,
                solids_tph=[[15, 10], [15, 10], [15, 10], [15, 10]],
            ),
            FeedSpec(
                target=PortRef(unit="mix", port="second"),
                water_tph=50.0,
                solids_tph=[[0, 0], [0, 0], [0, 0], [0, 0]],
            ),
        ],
    )
    res = simulate(proj)
    s1 = _stream(res, "div", "first")
    s2 = _stream(res, "div", "second")
    passed = (
        res.global_residual_tph < 1e-12
        and abs(s1.solids_tph - 35.0) < 1e-9
        and abs(s2.solids_tph - 65.0) < 1e-9
    )
    return _demo_result(
        demo_id=5,
        slug="mass_balance",
        title="Balanço de massa, água e espécies (Fe/SiO2)",
        input_summary={"feed_solids_tph": 100.0, "feed_water_tph": 150.0, "split": 0.35},
        hypotheses=["Divisão isocinética sem perdas nem reações químicas."],
        model_used="core.mixer + core.splitter",
        expected={"first_tph": 35.0, "second_tph": 65.0, "residual_lt": 1e-12},
        actual={
            "first_tph": round(s1.solids_tph, 6),
            "second_tph": round(s2.solids_tph, 6),
            "fe_pct": round(s1.fe_percent or 0.0, 2),
            "residual_tph": res.global_residual_tph,
        },
        tolerance="< 1e-12 t/h",
        passed=passed,
    )


def demo_06() -> dict[str, Any]:
    params = dict(_EQUIP["grinding.plitt_cyclone"].example_params(6))
    proj = Project(
        name="demo_06_hidrociclone",
        apertures_um=[1000.0, 500.0, 250.0, 125.0, 63.0],
        species=[SpeciesSpec(id="minerio", density_t_m3=3.2)],
        units=[UnitSpec(id="cyc", type="grinding.plitt_cyclone", params=params)],
        connections=[],
        feeds=[
            FeedSpec(
                target=PortRef(unit="cyc", port="feed"),
                water_tph=200.0,
                solids_tph=[[15.0], [20.0], [25.0], [20.0], [12.0], [8.0]],
            )
        ],
    )
    res = simulate(proj)
    of = _stream(res, "cyc", "overflow")
    uf = _stream(res, "cyc", "underflow")
    passed = (
        res.global_residual_tph < 1e-12
        and (of.p80_um or 0.0) < (uf.p80_um or 0.0)
        and abs(of.solids_tph + uf.solids_tph - 100.0) < 1e-9
    )
    return _demo_result(
        demo_id=6,
        slug="hydrocyclone_plitt",
        title="Simulação de hidrociclone (Modelo de Plitt)",
        input_summary={"feed_solids_tph": 100.0, "feed_water_tph": 200.0},
        hypotheses=["Fatores Plitt padrão (F1=F2=F3=F4=1.0), polpa sem viscosidade variável."],
        model_used="grinding.plitt_cyclone (Plitt 1976 / SysCAD)",
        expected={"overflow_p80_lt_underflow_p80": True, "mass_closure": 100.0},
        actual={
            "overflow_solids_tph": round(of.solids_tph, 3),
            "underflow_solids_tph": round(uf.solids_tph, 3),
            "overflow_p80_um": round(of.p80_um or 0.0, 2),
            "underflow_p80_um": round(uf.p80_um or 0.0, 2),
            "pressure_kpa": round(res.unit_indicators["cyc"]["Pressão (kPa)"], 2),
        },
        tolerance="< 1e-12 t/h",
        passed=passed,
    )


def demo_07() -> dict[str, Any]:
    params = dict(_EQUIP["grinding.plitt_cyclone"].example_params(6))
    p_true = Project(
        name="demo_07_cal_plitt",
        apertures_um=[1000.0, 500.0, 250.0, 125.0, 63.0],
        species=[SpeciesSpec(id="ore", density_t_m3=3.2)],
        units=[UnitSpec(id="cyc", type="grinding.plitt_cyclone", params=params)],
        connections=[],
        feeds=[
            FeedSpec(
                target=PortRef(unit="cyc", port="feed"),
                water_tph=200.0,
                solids_tph=[[15.0], [20.0], [25.0], [20.0], [12.0], [8.0]],
            )
        ],
    )
    r_true = simulate(p_true)
    uf = _stream(r_true, "cyc", "underflow")
    of = _stream(r_true, "cyc", "overflow")
    p_pert = p_true.model_copy(deep=True)
    p_pert.units[0].params.update(
        {"d50_factor": 1.3, "split_factor": 0.8, "sharpness_factor": 1.2, "pressure_factor": 1.2}
    )
    p_pert.measurements = [
        Measurement(
            source=PortRef(unit="cyc", port="underflow"), passing_percent=uf.passing_percent or []
        )
    ]
    cal = calibrate_cyclone(
        p_pert,
        "cyc",
        water_to_underflow=uf.water_tph / (uf.water_tph + of.water_tph),
        pressure_kpa=r_true.unit_indicators["cyc"]["Pressão (kPa)"],
    )
    passed = cal.rms_after_percent < 1e-3 and cal.rms_after_percent < cal.rms_before_percent
    return _demo_result(
        demo_id=7,
        slug="plitt_calibration",
        title="Calibração dos fatores F1–F4 de Plitt",
        input_summary={"perturbed_factors": [1.3, 0.8, 1.2, 1.2]},
        hypotheses=["Campanha sintética reconciliada em circuito aberto."],
        model_used="coreminer.calibration.calibrate_cyclone (least_squares)",
        expected={"rms_after_lt": 1e-3, "recovered_factors_near": 1.0},
        actual={
            "rms_before_pct": round(cal.rms_before_percent, 4),
            "rms_after_pct": round(cal.rms_after_percent, 6),
            "f1_to_f4": [
                round(cal.params.d50_factor, 4),
                round(cal.params.split_factor, 4),
                round(cal.params.sharpness_factor, 4),
                round(cal.params.pressure_factor, 4),
            ],
        },
        tolerance="RMS < 0.001%",
        passed=passed,
    )


def demo_08() -> dict[str, Any]:
    params = dict(_EQUIP["grinding.ball_mill_hf"].example_params(6))
    proj = Project(
        name="demo_08_moagem_hf",
        apertures_um=[1000.0, 500.0, 250.0, 125.0, 63.0],
        species=[SpeciesSpec(id="ore", density_t_m3=3.2)],
        units=[UnitSpec(id="mill", type="grinding.ball_mill_hf", params=params)],
        connections=[],
        feeds=[
            FeedSpec(
                target=PortRef(unit="mill", port="feed"),
                water_tph=45.0,
                solids_tph=[[10.0], [25.0], [25.0], [20.0], [12.0], [8.0]],
            )
        ],
    )
    res = simulate(proj)
    feed_p80 = res.feeds[0].p80_um or 0.0
    prod_p80 = _stream(res, "mill", "product").p80_um or 0.0
    passed = res.global_residual_tph < 1e-12 and prod_p80 < feed_p80
    return _demo_result(
        demo_id=8,
        slug="ball_mill_grinding",
        title="Moagem de bolas em circuito aberto (Herbst-Fuerstenau)",
        input_summary={"feed_solids_tph": 100.0, "feed_p80_um": round(feed_p80, 2)},
        hypotheses=["1-CSTR energético (King HFMI) com parâmetros demonstrativos (origem D)."],
        model_used="grinding.ball_mill_hf",
        expected={"product_p80_lt_feed_p80": True, "residual_lt": 1e-12},
        actual={
            "feed_p80_um": round(feed_p80, 2),
            "product_p80_um": round(prod_p80, 2),
            "residual_tph": res.global_residual_tph,
        },
        tolerance="< 1e-12 t/h",
        passed=passed,
    )


def demo_09() -> dict[str, Any]:
    proj = example_project()
    res = simulate(proj)
    prod = _stream(res, "ciclone", "overflow")
    passed = (
        res.global_residual_tph < 1e-8
        and abs(prod.solids_tph - 100.0) < 1e-6
        and res.iterations <= 50
    )
    return _demo_result(
        demo_id=9,
        slug="closed_grinding_circuit",
        title="Circuito fechado de moagem com reciclo (Wegstein)",
        input_summary={"example": "example_project()", "fresh_feed_tph": 100.0},
        hypotheses=["Reciclo resolvido pelo solver sequencial modular acelerado por Wegstein."],
        model_used="core.mixer + grinding.ball_mill_pbm + grinding.plitt_cyclone",
        expected={"product_solids_tph": 100.0, "residual_lt": 1e-8},
        actual={
            "iterations": res.iterations,
            "product_solids_tph": round(prod.solids_tph, 4),
            "product_p80_um": round(prod.p80_um or 0.0, 2),
            "global_residual_tph": res.global_residual_tph,
        },
        tolerance="< 1e-8 t/h",
        passed=passed,
    )


def demo_10() -> dict[str, Any]:
    proj = example_project()
    res = simulate(proj)
    fresh = sum(f.solids_tph for f in res.feeds)
    uf = _stream(res, "ciclone", "underflow").solids_tph
    cl_pct = 100.0 * uf / fresh
    passed = cl_pct > 50.0 and res.global_residual_tph < 1e-8
    return _demo_result(
        demo_id=10,
        slug="circulating_load",
        title="Cálculo de carga circulante em circuito fechado",
        input_summary={"fresh_feed_tph": fresh},
        hypotheses=["Carga circulante = 100 * sólidos(underflow) / sólidos(alimentação nova)."],
        model_used="example_project() + pós-processamento de correntes",
        expected={"circulating_load_pct_gt": 50.0},
        actual={"underflow_solids_tph": round(uf, 3), "circulating_load_pct": round(cl_pct, 2)},
        tolerance="Conservação < 1e-8 t/h",
        passed=passed,
    )


def demo_11() -> dict[str, Any]:
    proj = example_project()
    sens = coreminer.run_sensitivity(proj, "ciclone", "d50c_um", [100.0, 125.0, 160.0])
    p80s = [float((pt.product_p80_um or {}).get("ciclone.overflow") or 0.0) for pt in sens.points]
    passed = len(p80s) == 3 and p80s[0] < p80s[1] < p80s[2]
    return _demo_result(
        demo_id=11,
        slug="sensitivity_analysis",
        title="Análise de sensibilidade determinística (d50c do hidrociclone)",
        input_summary={"unit": "ciclone", "parameter": "d50c_um", "values": [100.0, 125.0, 160.0]},
        hypotheses=["Varredura 1D executando o solver oficial para cada ponto."],
        model_used="coreminer.analysis.run_sensitivity",
        expected={"monotonic_increasing_p80": True},
        actual={"product_p80_um": [round(x, 2) for x in p80s]},
        tolerance="Monotonicidade estrita",
        passed=passed,
    )


_CCDS_CACHE: Any = None


def _ccds_reference_design() -> Any:
    global _CCDS_CACHE
    if _CCDS_CACHE is None:
        req = DesignRequest(
            apertures_um=[2000.0, 1000.0, 500.0, 250.0, 125.0, 63.0],
            species=[SpeciesSpec(id="ore", density_t_m3=3.2)],
            feed_solids_tph=[[5.0], [15.0], [30.0], [25.0], [15.0], [6.0], [4.0]],
            feed_solids_percent=65.0,
            bond_wi_kwh_t=Sourced(value=12.0, origin="D"),
            target_p80_um=150.0,
            search_method="direct",
        )
        _CCDS_CACHE = design_grinding(req, popsize=5, maxiter=8)
    return _CCDS_CACHE


def demo_12() -> dict[str, Any]:
    res = _ccds_reference_design()
    passed = (
        res.status == "ok"
        and res.achieved_p80_um is not None
        and abs(res.achieved_p80_um - 150.0) <= 5.0
    )
    return _demo_result(
        demo_id=12,
        slug="circuit_optimization_ccds",
        title="Otimização energética de circuito de moagem (CCDS Etapa 1)",
        input_summary={"target_p80_um": 150.0, "bond_wi_kwh_t": 12.0, "method": "direct"},
        hypotheses=["CCDS Etapa 1 experimental (origem D), carga circulante <= 400%."],
        model_used="coreminer.design.optimize.design_grinding",
        expected={"status": "ok", "target_p80_um": 150.0},
        actual={
            "status": res.status,
            "achieved_p80_um": round(res.achieved_p80_um or 0.0, 2),
            "specific_energy_kwh_t": round(res.specific_energy_kwh_t or 0.0, 3),
        },
        tolerance="|P80 - 150| <= 5 µm",
        passed=passed,
    )


def demo_13() -> dict[str, Any]:
    res = _ccds_reference_design()
    if res.mill is None or res.cyclones is None:
        raise RuntimeError(
            "Resultado obrigatório ausente na demonstração (res.mill, res.cyclones)."
        )
    passed = res.mill.diameter_m > 0 and res.mill.length_m > 0 and res.cyclones.n_units >= 1
    return _demo_result(
        demo_id=13,
        slug="equipment_sizing",
        title="Dimensionamento preliminar de moinho de bolas + bateria de ciclones",
        input_summary={"feed_tph": 100.0, "target_p80_um": 150.0},
        hypotheses=["Dimensionamento preliminar Bond/Austin (1990) + confirmação Plitt (CCDS)."],
        model_used="coreminer.design.mill + coreminer.design.cyclone",
        expected={"mill_D_L_positive": True, "cyclones_ge_1": True},
        actual={
            "mill_diameter_m": round(res.mill.diameter_m, 2),
            "mill_length_m": round(res.mill.length_m, 2),
            "mill_power_kw": round(res.mill.absorbed_power_kw, 1),
            "cyclone_units": res.cyclones.n_units,
            "cyclone_pressure_kpa": round(res.cyclones.pressure_kpa, 2),
        },
        tolerance="Dimensões fisicamente positivas",
        passed=passed,
    )


def demo_14() -> dict[str, Any]:
    params = dict(_EQUIP["concentration.wet_drum_magnetic"].example_params(5))
    proj = Project(
        name="demo_14_magnetica",
        apertures_um=[500.0, 250.0, 125.0, 63.0],
        species=[
            SpeciesSpec(id="magnetita", density_t_m3=5.1, fe_percent=72.4, sio2_percent=0.0),
            SpeciesSpec(id="quartzo", density_t_m3=2.65, fe_percent=0.0, sio2_percent=100.0),
        ],
        units=[UnitSpec(id="lims", type="concentration.wet_drum_magnetic", params=params)],
        connections=[],
        feeds=[
            FeedSpec(
                target=PortRef(unit="lims", port="feed"),
                water_tph=200.0,
                solids_tph=[[10, 10], [10, 10], [10, 10], [10, 10], [10, 10]],
            )
        ],
    )
    res = simulate(proj)
    conc = _stream(res, "lims", "concentrate")
    tails = _stream(res, "lims", "tailings")
    passed = res.global_residual_tph < 1e-12 and (conc.fe_percent or 0.0) > (
        tails.fe_percent or 0.0
    )
    return _demo_result(
        demo_id=14,
        slug="magnetic_separation",
        title="Separação magnética úmida (Tambor LIMS — King WDM2)",
        input_summary={"feed_solids_tph": 100.0, "species": ["magnetita", "quartzo"]},
        hypotheses=["Modelo King WDM2 sem campo em Tesla explícito (parâmetros demonstrativos)."],
        model_used="concentration.wet_drum_magnetic",
        expected={"conc_fe_gt_tails_fe": True, "residual_lt": 1e-12},
        actual={
            "concentrate_tph": round(conc.solids_tph, 3),
            "concentrate_fe_pct": round(conc.fe_percent or 0.0, 2),
            "tailings_fe_pct": round(tails.fe_percent or 0.0, 2),
        },
        tolerance="< 1e-12 t/h",
        passed=passed,
    )


def demo_15() -> dict[str, Any]:
    params = dict(_EQUIP["concentration.flotation_klimpel"].example_params(5))
    proj = Project(
        name="demo_15_flotacao",
        apertures_um=[500.0, 250.0, 125.0, 63.0],
        species=[
            SpeciesSpec(id="valioso", density_t_m3=4.5, fe_percent=65.0),
            SpeciesSpec(id="ganga", density_t_m3=2.7, sio2_percent=100.0),
        ],
        units=[UnitSpec(id="flot", type="concentration.flotation_klimpel", params=params)],
        connections=[],
        feeds=[
            FeedSpec(
                target=PortRef(unit="flot", port="feed"),
                water_tph=250.0,
                solids_tph=[[5, 15], [5, 15], [5, 15], [5, 15], [5, 15]],
            )
        ],
    )
    res = simulate(proj)
    froth = _stream(res, "flot", "froth")
    tails = _stream(res, "flot", "tails")
    passed = (
        res.global_residual_tph < 1e-12 and abs(froth.solids_tph + tails.solids_tph - 100.0) < 1e-9
    )
    return _demo_result(
        demo_id=15,
        slug="flotation_klimpel",
        title="Flotação cinética (King MKLIM)",
        input_summary={"feed_solids_tph": 100.0, "species": ["valioso", "ganga"]},
        hypotheses=["CSTR de 1ª ordem com R_inf (sem química de reagentes/pH/espuma)."],
        model_used="concentration.flotation_klimpel",
        expected={"mass_closure": 100.0, "residual_lt": 1e-12},
        actual={
            "froth_tph": round(froth.solids_tph, 3),
            "tails_tph": round(tails.solids_tph, 3),
            "residual_tph": res.global_residual_tph,
        },
        tolerance="< 1e-12 t/h",
        passed=passed,
    )


def demo_16() -> dict[str, Any]:
    cyc_params = dict(_EQUIP["classification.cyclone_battery"].example_params(6))
    cyc_params["units_in_parallel"] = 4
    proj = Project(
        name="demo_16_diagnostico",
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
    res = simulate(proj)
    passed = len(res.warnings) >= 2 and res.global_residual_tph < 1e-12
    return _demo_result(
        demo_id=16,
        slug="process_diagnostics",
        title="Diagnóstico de gargalos hidráulicos (sobrepressão e roping)",
        input_summary={"feed_solids_tph": 300.0, "units_in_parallel": 4},
        hypotheses=["Condição deliberadamente fora da janela hidráulica para testar alertas."],
        model_used="classification.cyclone_battery",
        expected={"warnings_count_ge": 2},
        actual={"warnings_count": len(res.warnings), "warnings": res.warnings},
        tolerance=">= 2 alertas emitidos",
        passed=passed,
    )


def demo_17() -> dict[str, Any]:
    proj = example_project()
    sp_id = proj.species[0].id
    template_bytes = build_template(proj)
    # Cria planilha de usuário para testar mapping (Minha planilha) sem alterar original
    wb = openpyxl.Workbook()
    ws = wb.active
    if ws is None:
        raise RuntimeError("Resultado obrigatório ausente na demonstração (ws).")
    ws.title = "Lab"
    ws.append(["Abertura", sp_id])
    for val in [20.0, 25.0, 20.0, 15.0, 12.0, 8.0]:
        ws.append(["classe", val])
    buf = io.BytesIO()
    wb.save(buf)
    user_xlsx = buf.getvalue()
    view = inspect_sheet(user_xlsx, proj)
    preview = read_mapped(
        user_xlsx,
        proj,
        Mapping(
            sheet=view.sheet,
            first_row=2,
            columns={sp_id: 2},
            target=proj.feeds[0].target,
            kind="tph",
            water_tph=150.0,
        ),
    )
    mapped_total = (
        sum(v for row in preview.feeds[0].solids_tph for v in row) if preview.feeds else 0.0
    )
    passed = len(template_bytes) > 1000 and abs(mapped_total - 100.0) < 1e-9
    return _demo_result(
        demo_id=17,
        slug="excel_adapter",
        title="Excel Adapter (Template protegido + Minha planilha + leitura mapeada)",
        input_summary={"template_bytes": len(template_bytes), "sheet": view.sheet},
        hypotheses=["Arquivo original imutável; proteção contra Excel Formula Injection ativa."],
        model_used="coreminer.template + coreminer.mapping",
        expected={"mapped_solids_tph": 100.0},
        actual={
            "template_bytes": len(template_bytes),
            "mapped_solids_tph": round(mapped_total, 4),
        },
        tolerance="Exato (100.0 t/h)",
        passed=passed,
    )


def demo_18() -> dict[str, Any]:
    # Cliente real via subprocesso stdio + cliente HTTP POST /mcp
    proj_dict = example_project().model_dump(mode="json")
    msgs = (
        "\n".join(
            [
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
                json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": 2,
                        "method": "tools/call",
                        "params": {"name": "run_simulation", "arguments": {"project": proj_dict}},
                    }
                ),
            ]
        )
        + "\n"
    )
    proc = subprocess.run(
        [sys.executable, "-m", "coreminer.cli", "mcp"],
        input=msgs,
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
    )
    stdio_resps = [json.loads(line) for line in proc.stdout.splitlines() if line.strip()]
    stdio_p80 = stdio_resps[1]["result"]["structuredContent"]["result"]["streams"][-1]["p80_um"]

    client = TestClient(app, base_url="http://127.0.0.1")
    http_resp = client.post(
        "/mcp",
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {"name": "run_simulation", "arguments": {"project": proj_dict}},
        },
    ).json()
    http_p80 = http_resp["result"]["structuredContent"]["result"]["streams"][-1]["p80_um"]
    passed = abs(stdio_p80 - http_p80) < 1e-12
    return _demo_result(
        demo_id=18,
        slug="mcp_real_client",
        title="MCP local via subprocesso stdio e TestClient HTTP em memória",
        input_summary={"transports": ["stdio (OS pipe)", "Streamable HTTP (POST /mcp)"]},
        hypotheses=["Protocolo MCP 2025-03-26 JSON-RPC 2.0 sobre o mesmo solver oficial."],
        model_used="coreminer.mcp_server (stdio + FastAPI /mcp)",
        expected={"stdio_equals_http_within": 1e-12},
        actual={"stdio_p80_um": round(stdio_p80, 6), "http_p80_um": round(http_p80, 6)},
        tolerance="< 1e-12 µm",
        passed=passed,
    )


def demo_19() -> dict[str, Any]:
    # Chamadas locais determinísticas, sem um agente externo.
    csv_raw = b"Malha (mm);Passante (%)\n1,0;95,0\n0,5;70,0\n0,25;42,0\n0,125;20,0\n0,063;8,0\n"
    b64 = base64.b64encode(csv_raw).decode("ascii")
    s1 = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "inspect_dataset",
                "arguments": {"filename": "lab.csv", "file_base64": b64},
            },
        }
    )
    s2 = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "import_dataset",
                "arguments": {
                    "filename": "lab.csv",
                    "file_base64": b64,
                    "size_col": 1,
                    "value_col": 2,
                    "first_data_row": 2,
                    "size_unit": "mm",
                    "distribution_kind": "cumulative_passing_pct",
                    "total_solids_tph": 100.0,
                    "target_apertures_um": [1000.0, 500.0, 250.0, 125.0, 63.0],
                },
            },
        }
    )
    if s1 is None or s2 is None:
        raise RuntimeError("Resultado obrigatório ausente na demonstração (s1, s2).")
    solids_cls = s2["result"]["structuredContent"]["solids_by_class_tph"]
    proj = example_project()
    proj.feeds[0].solids_tph = [[v] for v in solids_cls]
    s3 = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "run_simulation",
                "arguments": {"project": proj.model_dump(mode="json")},
            },
        }
    )
    if s3 is None:
        raise RuntimeError("Resultado obrigatório ausente na demonstração (s3).")
    sim_out = s3["result"]["structuredContent"]["result"]
    passed = s3["result"]["isError"] is False and sim_out["global_residual_tph"] < 1e-8
    return _demo_result(
        demo_id=19,
        slug="ai_agent_mcp_workflow",
        title="Sequência local de chamadas MCP por script, sem agente externo",
        input_summary={"steps": ["inspect_dataset", "import_dataset", "run_simulation"]},
        hypotheses=["O script chama ferramentas MCP locais e o solver oficial executa o cálculo."],
        model_used="MCP tool chain → example_project (Wegstein)",
        expected={"tool_chain_success": True, "residual_lt": 1e-8},
        actual={
            "iterations": sim_out["iterations"],
            "global_residual_tph": sim_out["global_residual_tph"],
        },
        tolerance="< 1e-8 t/h",
        passed=passed,
    )


def demo_20() -> dict[str, Any]:
    proj = iron_ore_project()
    res = simulate(proj)
    xlsx_bytes = to_xlsx(proj, res)
    csv_bytes = to_csv(proj, res)
    passed = len(xlsx_bytes) > 2000 and len(csv_bytes) > 500 and res.global_residual_tph < 1e-8
    return _demo_result(
        demo_id=20,
        slug="technical_report_export",
        title="Exportação de relatório técnico reproduzível (.xlsx + .csv pt-BR)",
        input_summary={"project": "iron_ore_project() (8 blocos)"},
        hypotheses=[
            "Exportação multi-aba Excel e CSV pt-BR com proteção OWASP contra Formula Injection."
        ],
        model_used="coreminer.spreadsheet.to_xlsx + to_csv",
        expected={"xlsx_gt_2kb": True, "csv_gt_500b": True},
        actual={
            "xlsx_bytes": len(xlsx_bytes),
            "csv_bytes": len(csv_bytes),
            "global_residual_tph": res.global_residual_tph,
        },
        tolerance="Arquivos íntegros + resíduo < 1e-8 t/h",
        passed=passed,
    )


def demo_21() -> dict[str, Any]:
    # Itabirito real (o mesmo pedido dos testes da Etapa 2): 500 t/h, 60 % hematita.
    sizes = [5.0, 15, 20, 20, 10, 10, 10, 6, 4]
    request = {
        "apertures_um": [25000.0, 12500.0, 6300.0, 2000.0, 1000.0, 500.0, 150.0, 45.0],
        "species": [
            {"id": "hematita", "density_t_m3": 5.26, "fe_percent": 69.9, "sio2_percent": 0},
            {"id": "quartzo", "density_t_m3": 2.65, "fe_percent": 0, "sio2_percent": 100},
        ],
        "feed_solids_tph": [[5.0 * s * 0.6, 5.0 * s * 0.4] for s in sizes],
        "feed_solids_percent": 60.0,
        "bond_wi_kwh_t": {"value": 12.0, "origin": "D"},
        "min_fe_percent": 67.0,
        "max_sio2_percent": 1.5,
        "product_p80_um": 45.0,
    }
    resp = handle_jsonrpc_message(
        {
            "jsonrpc": "2.0",
            "id": 21,
            "method": "tools/call",
            "params": {"name": "synthesize_circuit", "arguments": {"request": request}},
        }
    )
    if resp is None:
        raise RuntimeError("Resultado obrigatório ausente na demonstração (resp).")
    out = resp["result"]["structuredContent"]
    result = out["result"]
    grinding = result["grinding"] or {}
    passed = (
        resp["result"]["isError"] is False
        and result["status"] == "no_feasible"
        and grinding.get("status") == "infeasible"
        and result["alternatives"] == []
        and out["fast_budget"] is True
    )
    return _demo_result(
        demo_id=21,
        slug="concentration_synthesis_mcp",
        title="Síntese de circuito de concentração via MCP (CCDS Etapa 2, itabirito real)",
        input_summary={
            "min_fe_percent": 67.0,
            "max_sio2_percent": 1.5,
            "product_p80_um": 45.0,
            "feed_tph": 500.0,
            "fast": True,
        },
        hypotheses=[
            "Cinética de moagem HF, flotação e separação de exemplo (origem D).",
            "Wi 12 kWh/t com origem D; energia reportada só de cominuição.",
        ],
        model_used="MCP synthesize_circuit → coreminer.design.synthesize.synthesize_circuit",
        expected={"status": "no_feasible", "grinding_status": "infeasible"},
        actual={
            "status": result["status"],
            "grinding_status": grinding.get("status"),
            "n_alternatives": len(result["alternatives"]),
            "mcp_caps": out["memory"].get("mcp_caps"),
            "budget_notice": out["budget_notice"],
            "diagnosis": result["diagnosis"],
        },
        tolerance=(
            "Limite honesto: P80 45 µm não é atingível com a cinética de moagem de exemplo; "
            "faltam ensaios de moagem calibrados."
        ),
        passed=passed,
    )


ALL_DEMOS = [
    demo_01,
    demo_02,
    demo_03,
    demo_04,
    demo_05,
    demo_06,
    demo_07,
    demo_08,
    demo_09,
    demo_10,
    demo_11,
    demo_12,
    demo_13,
    demo_14,
    demo_15,
    demo_16,
    demo_17,
    demo_18,
    demo_19,
    demo_20,
    demo_21,
]
