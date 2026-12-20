"""Testes de hardening de segurança: planilhas, CSV, XXE, kill-switch e erros HTTP."""

from __future__ import annotations

import io
from pathlib import Path

import openpyxl
import openpyxl.xml
import pytest
from fastapi.testclient import TestClient

from coreminer.api import app
from coreminer.example import example_project
from coreminer.project import FeedSpec, PortRef, Project, SpeciesSpec, UnitSpec, simulate
from coreminer.spreadsheet import to_csv
from coreminer.template import build_template
from coreminer.user_models import load_errors, set_models_dir, user_models, user_models_disabled


def test_defusedxml_is_active_in_openpyxl() -> None:
    assert openpyxl.xml.DEFUSEDXML is True


def test_build_template_prevents_excel_formula_injection() -> None:
    project = Project(
        name='=HYPERLINK("http://evil","click")',
        apertures_um=[1000.0, 500.0, 250.0],
        species=[SpeciesSpec(id="=cmd|' /C calc'!A0", density_t_m3=3.0)],
        units=[UnitSpec(id="=SUM(1,1)", type="core.splitter", params={"fraction_to_first": 0.5})],
        connections=[],
        feeds=[
            FeedSpec(
                target=PortRef(unit="=SUM(1,1)", port="feed"),
                solids_tph=[[10.0], [10.0], [10.0], [10.0]],
                water_tph=20.0,
            )
        ],
    )
    raw = build_template(project)
    book = openpyxl.load_workbook(io.BytesIO(raw))
    try:
        for sheet_name in ("Alimentação", "Dados medidos"):
            sheet = book[sheet_name]
            for row in sheet.iter_rows():
                for cell in row:
                    if isinstance(cell.value, str) and cell.value.startswith("="):
                        assert cell.data_type == "s"
    finally:
        book.close()


def test_to_csv_escapes_tab_cr_and_leading_space_formulas() -> None:
    project = Project(
        name=" =cmd|' /C calc'!A0",
        apertures_um=[1000.0, 500.0],
        species=[SpeciesSpec(id="\t=1+1", density_t_m3=3.0)],
        units=[UnitSpec(id="div", type="core.splitter", params={"fraction_to_first": 0.5})],
        connections=[],
        feeds=[
            FeedSpec(
                target=PortRef(unit="div", port="feed"),
                solids_tph=[[10.0], [10.0], [10.0]],
                water_tph=20.0,
            )
        ],
    )
    res = simulate(project)
    csv_text = to_csv(project, res).decode("utf-8-sig")
    assert "' =cmd|' /C calc'!A0" in csv_text
    assert "'\t=1+1" in csv_text


def test_user_models_kill_switch_blocks_execution(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    marker = tmp_path / "executed.txt"
    evil = tmp_path / "probe.py"
    evil.write_text(
        f"from pathlib import Path\nPath({str(marker)!r}).write_text('pwned')\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("COREMINER_DISABLE_USER_MODELS", "true")
    set_models_dir(tmp_path)
    try:
        assert user_models_disabled() is True
        assert user_models() == {}
        assert load_errors() == ()
        assert not marker.exists()
    finally:
        set_models_dir(None)


def test_api_runtime_error_returns_http_400(monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_args: object, **_kwargs: object) -> object:
        raise RuntimeError("Falha simulada do otimizador")

    monkeypatch.setattr("coreminer.api.calibrate_cyclone", boom)
    client = TestClient(app, base_url="http://127.0.0.1")
    proj = example_project().model_dump(mode="json")
    resp = client.post(
        "/api/calibrate/plitt",
        json={"project": proj, "unit": "ciclone", "water_to_underflow": 0.2},
    )
    assert resp.status_code == 400
    assert "Falha simulada do otimizador" in resp.json()["message"]
