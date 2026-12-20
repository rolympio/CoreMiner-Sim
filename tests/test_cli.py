"""Testes automatizados da CLI oficial do CoreMiner-Sim."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from coreminer.cli import main


def test_cli_init_validate_simulate_export_report_and_benchmark(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    proj_file = tmp_path / "circuito.json"
    assert main(["init", "--kind", "grinding", "--out", str(proj_file), "--json"]) == 0
    out_init = json.loads(capsys.readouterr().out)
    assert out_init["status"] == "ok"
    assert proj_file.is_file()

    assert main(["validate", str(proj_file), "--json"]) == 0
    out_val = json.loads(capsys.readouterr().out)
    assert out_val["valid"] is True
    assert out_val["units"] == 4

    sim_out = tmp_path / "sim.json"
    assert main(["simulate", str(proj_file), "--out", str(sim_out), "--json"]) == 0
    out_sim = json.loads(capsys.readouterr().out)
    assert out_sim["result"]["iterations"] == 12
    assert out_sim["result"]["global_residual_tph"] < 1e-6
    assert sim_out.is_file()

    assert (
        main(
            [
                "sensitivity",
                str(proj_file),
                "--unit",
                "ciclone",
                "--param",
                "d50c_um",
                "--values",
                "90,125,180",
                "--json",
            ]
        )
        == 0
    )
    out_sens = json.loads(capsys.readouterr().out)
    assert len(out_sens["points"]) == 3
    assert all(p["status"] == "ok" for p in out_sens["points"])

    xlsx_path = tmp_path / "relatorio.xlsx"
    assert (
        main(["export", str(proj_file), "--format", "xlsx", "--out", str(xlsx_path), "--json"]) == 0
    )
    capsys.readouterr()
    assert xlsx_path.is_file()
    assert xlsx_path.stat().st_size > 1000

    md_path = tmp_path / "relatorio.md"
    assert main(["report", str(proj_file), "--out", str(md_path)]) == 0
    capsys.readouterr()
    assert "não validados com dados industriais reais" in md_path.read_text(encoding="utf-8")

    assert main(["benchmark", "--json"]) == 0
    out_bench = json.loads(capsys.readouterr().out)
    assert out_bench["tier"] == "tier-1-verification"
    assert len(out_bench["cases"]) == 3


def test_cli_equipment_import_and_error_exit_codes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert main(["equipment", "--json"]) == 0
    eq = json.loads(capsys.readouterr().out)
    assert eq["count"] >= 55

    csv_file = tmp_path / "lab.csv"
    csv_file.write_text(
        "Abertura (mm);Passante Acumulado (%)\n1,0;95,0\n0,5;70,0\n0,25;45,0\n0,125;20,0\n",
        encoding="utf-8-sig",
    )
    assert main(["import", str(csv_file), "--inspect", "--json"]) == 0
    insp = json.loads(capsys.readouterr().out)
    assert insp["suggested_size_unit"] == "mm"
    assert insp["suggested_kind"] == "cumulative_passing_pct"

    assert (
        main(
            [
                "import",
                str(csv_file),
                "--size-col",
                "1",
                "--value-col",
                "2",
                "--first-row",
                "2",
                "--size-unit",
                "mm",
                "--kind",
                "cumulative_passing_pct",
                "--total-tph",
                "100",
                "--json",
            ]
        )
        == 0
    )
    imp = json.loads(capsys.readouterr().out)
    assert imp["total_solids_tph"] == pytest.approx(100.0)

    # Arquivo inexistente deve retornar exit code 2.
    assert main(["simulate", str(tmp_path / "nao_existe.json")]) == 2
