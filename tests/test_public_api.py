"""Testes da API Python pública e da análise de sensibilidade."""

from __future__ import annotations

import subprocess
import sys

import pytest

import coreminer


def test_public_api_does_not_import_fastapi() -> None:
    code = (
        "import sys, coreminer; "
        "assert 'fastapi' not in sys.modules; "
        "assert 'uvicorn' not in sys.modules; "
        "assert len(coreminer.load_equipment_types()) >= 55"
    )
    proc = subprocess.run(  # noqa: S603
        [sys.executable, "-c", code], capture_output=True, text=True, check=False
    )
    assert proc.returncode == 0, proc.stderr


def test_run_sensitivity_executes_official_solver() -> None:
    project = coreminer.example_project()
    sens = coreminer.run_sensitivity(project, "ciclone", "d50c_um", [80.0, 125.0, 200.0])
    assert sens.unit_id == "ciclone"
    assert sens.parameter == "d50c_um"
    assert len(sens.points) == 3
    assert all(p.status == "ok" for p in sens.points)

    p80s = [p.product_p80_um["ciclone.overflow"] for p in sens.points]
    assert all(v is not None for v in p80s)
    # Corte mais grosso no ciclone deve produzir overflow mais grosso (P80 crescente).
    assert p80s[0] < p80s[1] < p80s[2]  # type: ignore[operator]
    assert all((p.global_residual_tph or 0.0) < 1e-6 for p in sens.points)


def test_run_sensitivity_isolates_invalid_point_and_rejects_unknown_unit() -> None:
    project = coreminer.example_project()
    sens = coreminer.run_sensitivity(project, "ciclone", "d50c_um", [125.0, -5.0])
    assert sens.points[0].status == "ok"
    assert sens.points[1].status == "error"
    assert sens.points[1].error

    with pytest.raises(ValueError, match="Equipamento não encontrado"):
        coreminer.run_sensitivity(project, "inexistente", "d50c_um", [100.0])
