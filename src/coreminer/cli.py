"""Interface de linha de comando (CLI) oficial do CoreMiner-Sim.

Aciona exclusivamente o núcleo oficial (sem duplicar o solver) com suporte a
saída legível por humanos e saída estruturada `--json`.

Códigos de retorno:
- 0: sucesso
- 2: erro de uso, arquivo ou validação de dados/schema
- 3: erro de simulação, convergência ou balanço de massa
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Sequence
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from coreminer.analysis import run_sensitivity
from coreminer.calibration import calibrate_cyclone
from coreminer.design.concentration_memory import concentration_memory
from coreminer.design.concentration_schema import ConcentrationRequest
from coreminer.design.memory import calc_memory
from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DesignRequest
from coreminer.design.synthesize import synthesize_circuit
from coreminer.equipment import load_equipment_types
from coreminer.example import example_project, iron_ore_project, pelletizing_project
from coreminer.importers import DistributionKind, SizeUnit, import_psd_dataset, inspect_dataset
from coreminer.mcp_server import serve_stdio
from coreminer.project import Project, build_units, simulate
from coreminer.solver.circuit import UnitError
from coreminer.solver.fixed_point import ConvergenceError
from coreminer.spreadsheet import to_csv, to_xlsx

try:
    _VERSION = version("coreminer")
except PackageNotFoundError:  # pragma: no cover
    _VERSION = "0.0.0"


def _emit(payload: dict[str, Any], as_json: bool, human_lines: list[str]) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        print("\n".join(human_lines))


def _load_project(path: Path) -> Project:
    if not path.is_file():
        raise FileNotFoundError(f"Arquivo de projeto não encontrado: {path}")
    return Project.model_validate_json(path.read_text(encoding="utf-8"))


def _cmd_init(args: argparse.Namespace) -> int:
    builders = {
        "grinding": example_project,
        "pelletizing": pelletizing_project,
        "iron_ore": iron_ore_project,
    }
    project = builders[args.kind]()
    data = project.model_dump_json(indent=2)
    if args.out:
        Path(args.out).write_text(data, encoding="utf-8")
        _emit(
            {"status": "ok", "kind": args.kind, "out": str(args.out)},
            args.json,
            [f"Projeto demonstrativo ({args.kind}) gravado em {args.out}"],
        )
    else:
        print(data)
    return 0


def _cmd_equipment(args: argparse.Namespace) -> int:
    types = load_equipment_types()
    if args.type:
        if args.type not in types:
            raise ValueError(f"Equipamento não encontrado: {args.type}")
        cls = types[args.type]
        payload = {
            "type_id": cls.type_id,
            "name": cls.name,
            "version": cls.version,
            "inputs": list(cls.inputs),
            "outputs": list(cls.outputs),
            "params_schema": cls.Params.model_json_schema(),
            "example_params": cls.example_params(args.n_classes),
        }
        _emit(
            payload,
            args.json,
            [
                f"{cls.type_id} — {cls.name} (v{cls.version})",
                f"Entradas: {', '.join(cls.inputs)} | Saídas: {', '.join(cls.outputs)}",
            ],
        )
        return 0
    items = [
        {"type_id": c.type_id, "name": c.name, "version": c.version}
        for c in sorted(types.values(), key=lambda x: x.type_id)
    ]
    _emit(
        {"count": len(items), "equipment": items},
        args.json,
        [
            f"{len(items)} equipamentos registrados:",
            *[f"- {i['type_id']} ({i['name']})" for i in items],
        ],
    )
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    project = _load_project(Path(args.project))
    units = build_units(project)
    payload = {
        "valid": True,
        "name": project.name,
        "units": len(units),
        "connections": len(project.connections),
        "feeds": len(project.feeds),
    }
    _emit(payload, args.json, [f"Projeto válido: {project.name} ({len(units)} equipamentos)"])
    return 0


def _cmd_simulate(args: argparse.Namespace) -> int:
    project = _load_project(Path(args.project))
    t0 = time.perf_counter()
    res = simulate(project)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    payload = {
        "coreminer_version": _VERSION,
        "elapsed_ms": elapsed_ms,
        "result": res.model_dump(mode="json"),
    }
    if args.out:
        Path(args.out).write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    prods = [s for s in res.streams if s.is_product]
    lines = [
        f"Simulação concluída em {elapsed_ms:.2f} ms | Iterações: {res.iterations} | "
        f"Resíduo global: {res.global_residual_tph:.3e} t/h",
        *[
            f"  Produto {p.source.unit}.{p.source.port}: {p.solids_tph:.2f} t/h sólidos, "
            f"{p.water_tph:.2f} t/h água, P80={p.p80_um:.2f} µm"
            if p.p80_um is not None
            else f"  Produto {p.source.unit}.{p.source.port}: {p.solids_tph:.2f} t/h sólidos"
            for p in prods
        ],
    ]
    _emit(payload, args.json, lines)
    return 0


def _cmd_sensitivity(args: argparse.Namespace) -> int:
    project = _load_project(Path(args.project))
    values = [float(v.strip()) for v in str(args.values).split(",") if v.strip()]
    res = run_sensitivity(project, args.unit, args.param, values)
    payload = res.model_dump(mode="json")
    lines = [
        f"Sensibilidade em {res.unit_id}.{res.parameter} ({len(res.points)} pontos):",
        *[f"  {p.value:g} -> {p.status} | P80={p.product_p80_um}" for p in res.points],
    ]
    _emit(payload, args.json, lines)
    return 0


def _cmd_calibrate(args: argparse.Namespace) -> int:
    project = _load_project(Path(args.project))
    cal = calibrate_cyclone(
        project,
        args.unit,
        args.water_to_underflow,
        pressure_kpa=args.pressure_kpa,
    )
    payload = {
        "params": cal.params.model_dump(mode="json"),
        "rms_before_percent": cal.rms_before_percent,
        "rms_after_percent": cal.rms_after_percent,
        "warning": cal.warning,
    }
    _emit(
        payload,
        args.json,
        [
            f"Calibração Plitt ({args.unit}): RMS {cal.rms_before_percent:.3f}% -> "
            f"{cal.rms_after_percent:.4f}%"
        ],
    )
    return 0


def _cmd_optimize(args: argparse.Namespace) -> int:
    req_path = Path(args.request)
    if not req_path.is_file():
        raise FileNotFoundError(f"Requisição não encontrada: {req_path}")
    req = DesignRequest.model_validate_json(req_path.read_text(encoding="utf-8"))
    popsize, maxiter = (5, 8) if args.fast else (8, 25)
    result = design_grinding(req, popsize=popsize, maxiter=maxiter)
    memory = calc_memory(req, result)
    payload = {"result": result.model_dump(mode="json"), "memory": memory}
    if args.out:
        Path(args.out).write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    _emit(
        payload,
        args.json,
        [
            f"CCDS status={result.status} | P80={result.achieved_p80_um} µm | "
            f"Energia={result.specific_energy_kwh_t} kWh/t (Bond={result.bond_check_kwh_t})"
        ],
    )
    return 0


def _cmd_synthesize(args: argparse.Namespace) -> int:
    req_path = Path(args.request)
    if not req_path.is_file():
        raise FileNotFoundError(f"Pedido não encontrado: {req_path}")
    req = ConcentrationRequest.model_validate_json(req_path.read_text(encoding="utf-8"))
    result = synthesize_circuit(req)
    memory = concentration_memory(req, result)
    payload = {"result": result.model_dump(mode="json"), "memory": memory}
    if args.out:
        Path(args.out).write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    best = result.alternatives[0].metrics if result.alternatives else None
    lines = [
        f"Síntese status={result.status} | alternativas={len(result.alternatives)} | "
        f"rejeitados={len(result.rejected)}"
    ]
    if best is not None:
        lines.append(
            f"Melhor: Fe={best.fe_grade_percent:.2f}% SiO2={best.sio2_grade_percent:.2f}% "
            f"recuperação Fe={best.fe_recovery_percent:.1f}%"
        )
    lines += result.diagnosis
    _emit(payload, args.json, lines)
    return 0


def _cmd_import(args: argparse.Namespace) -> int:
    src = Path(args.file)
    if not src.is_file():
        raise FileNotFoundError(f"Arquivo não encontrado: {src}")
    raw = src.read_bytes()
    if args.inspect:
        info = inspect_dataset(raw, src.name, sheet=args.sheet)
        payload = info.model_dump(mode="json")
        _emit(
            payload,
            args.json,
            [
                f"Arquivo {src.name} ({info.file_format}) | Aba: {info.selected_sheet} | "
                f"Cabeçalho sugerido: linha {info.suggested_header_row}",
                f"Malha col={info.suggested_size_col} ({info.suggested_size_unit}) | "
                f"Valor col={info.suggested_value_col} ({info.suggested_kind})",
            ],
        )
        return 0
    if not all([args.size_col, args.value_col, args.first_row, args.size_unit, args.kind]):
        raise ValueError(
            "Para importar, informe --size-col, --value-col, --first-row, --size-unit e --kind "
            "(ou use --inspect primeiro)."
        )
    target_ap = (
        [float(x.strip()) for x in str(args.target_apertures).split(",") if x.strip()]
        if args.target_apertures
        else None
    )
    size_unit: SizeUnit = args.size_unit
    dist_kind: DistributionKind = args.kind
    imported = import_psd_dataset(
        raw,
        src.name,
        size_col=args.size_col,
        value_col=args.value_col,
        first_data_row=args.first_row,
        size_unit=size_unit,
        distribution_kind=dist_kind,
        total_solids_tph=args.total_tph,
        water_tph=args.water_tph,
        target_apertures_um=target_ap,
        sheet=args.sheet,
    )
    payload = imported.model_dump(mode="json")
    if args.out:
        Path(args.out).write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    _emit(
        payload,
        args.json,
        [
            f"Importado {src.name} ({imported.sheet}): {imported.total_solids_tph:.2f} t/h, "
            f"P80={imported.p80_um} µm, {len(imported.provenance)} células rastreadas"
        ],
    )
    return 0


def _cmd_benchmark(args: argparse.Namespace) -> int:
    cases = [
        ("grinding", example_project()),
        ("pelletizing", pelletizing_project()),
        ("iron_ore", iron_ore_project()),
    ]
    rows: list[dict[str, Any]] = []
    for name, proj in cases:
        t0 = time.perf_counter()
        res = simulate(proj)
        rows.append(
            {
                "case": name,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "iterations": res.iterations,
                "global_residual_tph": res.global_residual_tph,
            }
        )
    payload = {"tier": "tier-1-verification", "coreminer_version": _VERSION, "cases": rows}
    _emit(
        payload,
        args.json,
        [
            f"Benchmark CoreMiner v{_VERSION} (tier-1-verification):",
            *[
                f"  {r['case']}: {r['elapsed_ms']} ms | {r['iterations']} iter | "
                f"resíduo={r['global_residual_tph']:.2e} t/h"
                for r in rows
            ],
        ],
    )
    return 0


def _cmd_export(args: argparse.Namespace) -> int:
    project = _load_project(Path(args.project))
    res = simulate(project)
    raw = to_xlsx(project, res) if args.format == "xlsx" else to_csv(project, res)
    out = Path(args.out)
    out.write_bytes(raw)
    _emit(
        {"status": "ok", "format": args.format, "out": str(out), "bytes": len(raw)},
        args.json,
        [f"Relatório {args.format.upper()} exportado para {out} ({len(raw)} bytes)"],
    )
    return 0


def _cmd_report(args: argparse.Namespace) -> int:
    project = _load_project(Path(args.project))
    res = simulate(project)
    prods = [s for s in res.streams if s.is_product]
    lines = [
        f"# Relatório de Simulação — {project.name}",
        "",
        f"- **CoreMiner-Sim:** v{_VERSION}",
        f"- **Iterações Wegstein:** {res.iterations}",
        f"- **Resíduo global de massa:** `{res.global_residual_tph:.3e} t/h`",
        "- **Aviso científico:** *Modelos não validados com dados industriais reais.*",
        "",
        "## Produtos",
        "| Corrente | Sólidos (t/h) | Água (t/h) | % Sólidos | P80 (µm) | Fe (%) | Rec. Fe (%) |",
        "|---|---:|---:|---:|---:|---:|---:|",
        *[
            f"| `{p.source.unit}.{p.source.port}` | {p.solids_tph:.2f} | {p.water_tph:.2f} | "
            f"{p.solids_percent:.2f} | {p.p80_um if p.p80_um is not None else '-'} | "
            f"{p.fe_percent if p.fe_percent is not None else '-'} | "
            f"{p.fe_recovery_percent if p.fe_recovery_percent is not None else '-'} |"
            for p in prods
        ],
    ]
    md = "\n".join(lines) + "\n"
    if args.out:
        Path(args.out).write_text(md, encoding="utf-8")
        print(f"Relatório Markdown gravado em {args.out}")
    else:
        print(md)
    return 0


def _cmd_mcp(_: argparse.Namespace) -> int:
    serve_stdio()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="coreminer",
        description="CLI oficial do CoreMiner-Sim (usa exclusivamente o solver oficial).",
    )
    parser.add_argument("--version", action="version", version=f"coreminer {_VERSION}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Gera projeto demonstrativo JSON")
    p_init.add_argument(
        "--kind", choices=["grinding", "pelletizing", "iron_ore"], default="grinding"
    )
    p_init.add_argument("--out", help="Arquivo de saída .json")
    p_init.add_argument("--json", action="store_true")
    p_init.set_defaults(func=_cmd_init)

    p_eq = sub.add_parser("equipment", help="Lista equipamentos ou consulta schema")
    p_eq.add_argument("--type", help="type_id específico")
    p_eq.add_argument("--n-classes", type=int, default=6)
    p_eq.add_argument("--json", action="store_true")
    p_eq.set_defaults(func=_cmd_equipment)

    p_val = sub.add_parser("validate", help="Valida um arquivo Project JSON")
    p_val.add_argument("project")
    p_val.add_argument("--json", action="store_true")
    p_val.set_defaults(func=_cmd_validate)

    p_sim = sub.add_parser("simulate", help="Executa simulação real no solver oficial")
    p_sim.add_argument("project")
    p_sim.add_argument("--out", help="Grava resultado JSON")
    p_sim.add_argument("--json", action="store_true")
    p_sim.set_defaults(func=_cmd_simulate)

    p_sens = sub.add_parser("sensitivity", help="Executa análise de sensibilidade 1D")
    p_sens.add_argument("project")
    p_sens.add_argument("--unit", required=True)
    p_sens.add_argument("--param", required=True)
    p_sens.add_argument("--values", required=True, help="Lista separada por vírgulas")
    p_sens.add_argument("--json", action="store_true")
    p_sens.set_defaults(func=_cmd_sensitivity)

    p_cal = sub.add_parser("calibrate", help="Calibra hidrociclone Plitt (F1–F4)")
    p_cal.add_argument("project")
    p_cal.add_argument("--unit", required=True)
    p_cal.add_argument("--water-to-underflow", type=float, required=True)
    p_cal.add_argument("--pressure-kpa", type=float, default=None)
    p_cal.add_argument("--json", action="store_true")
    p_cal.set_defaults(func=_cmd_calibrate)

    p_opt = sub.add_parser("optimize", help="Executa projeto inverso CCDS Etapa 1")
    p_opt.add_argument("request")
    p_opt.add_argument("--fast", action="store_true", help="Orçamento rápido (5x8)")
    p_opt.add_argument("--out", help="Grava resultado + memória JSON")
    p_opt.add_argument("--json", action="store_true")
    p_opt.set_defaults(func=_cmd_optimize)

    p_syn = sub.add_parser("synthesize", help="Sintetiza circuitos de concentração (Etapa 2)")
    p_syn.add_argument("request", help="Pedido ConcentrationRequest em JSON")
    p_syn.add_argument("--out", help="Grava resultado + memória JSON")
    p_syn.add_argument("--json", action="store_true")
    p_syn.set_defaults(func=_cmd_synthesize)

    p_imp = sub.add_parser("import", help="Inspeciona ou importa planilha .xlsx/.csv/.tsv")
    p_imp.add_argument("file")
    p_imp.add_argument("--inspect", action="store_true")
    p_imp.add_argument("--sheet", default=None)
    p_imp.add_argument("--size-col", type=int, default=None)
    p_imp.add_argument("--value-col", type=int, default=None)
    p_imp.add_argument("--first-row", type=int, default=None)
    p_imp.add_argument("--size-unit", choices=["um", "mm", "cm"], default=None)
    p_imp.add_argument(
        "--kind",
        choices=[
            "cumulative_passing_pct",
            "cumulative_retained_pct",
            "retained_pct",
            "solids_tph",
            "solids_kgh",
            "solids_tpd",
        ],
        default=None,
    )
    p_imp.add_argument("--total-tph", type=float, default=None)
    p_imp.add_argument("--water-tph", type=float, default=0.0)
    p_imp.add_argument("--target-apertures", default=None, help="Aberturas alvo em µm (vírgulas)")
    p_imp.add_argument("--out", default=None)
    p_imp.add_argument("--json", action="store_true")
    p_imp.set_defaults(func=_cmd_import)

    p_bench = sub.add_parser("benchmark", help="Executa benchmarks tier-1 de verificação")
    p_bench.add_argument("--json", action="store_true")
    p_bench.set_defaults(func=_cmd_benchmark)

    p_exp = sub.add_parser("export", help="Simula e exporta relatório .xlsx ou .csv")
    p_exp.add_argument("project")
    p_exp.add_argument("--format", choices=["xlsx", "csv"], default="xlsx")
    p_exp.add_argument("--out", required=True)
    p_exp.add_argument("--json", action="store_true")
    p_exp.set_defaults(func=_cmd_export)

    p_rep = sub.add_parser("report", help="Gera relatório técnico em Markdown")
    p_rep.add_argument("project")
    p_rep.add_argument("--out", default=None)
    p_rep.set_defaults(func=_cmd_report)

    p_mcp = sub.add_parser("mcp", help="Inicia o servidor MCP oficial em modo stdio")
    p_mcp.add_argument("--transport", choices=["stdio"], default="stdio")
    p_mcp.set_defaults(func=_cmd_mcp)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (UnitError, ConvergenceError) as exc:
        print(f"Erro de simulação: {exc}", file=sys.stderr)
        return 3
    except (FileNotFoundError, ValidationError, ValueError, RuntimeError) as exc:
        print(f"Erro de validação/entrada: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
