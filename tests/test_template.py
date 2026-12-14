import base64
import io

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook

from coreminer.api import app
from coreminer.example import example_project
from coreminer.project import Measurement, PortRef, Project
from coreminer.spreadsheet import MAX_BYTES
from coreminer.template import build_template, parse_number, read_template

client = TestClient(app, base_url="http://127.0.0.1")


def with_measurement() -> Project:
    project = example_project()
    n = len(project.apertures_um)
    project.measurements = [
        Measurement(
            source=PortRef(unit="ciclone", port="underflow"),
            passing_percent=[100 - 20 * i for i in range(n)],
        )
    ]
    return project


def open_book(data: bytes) -> Workbook:
    return load_workbook(io.BytesIO(data))


def save(book: Workbook) -> bytes:
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def test_template_has_expected_sheets_and_hidden_meta() -> None:
    book = open_book(build_template(example_project()))
    assert book.sheetnames == ["Leia-me", "Alimentação", "Dados medidos", "_meta"]
    assert book["_meta"].sheet_state == "hidden"


def test_roundtrip_returns_same_numbers() -> None:
    project = with_measurement()
    preview = read_template(build_template(project), project)
    assert len(preview.feeds) == len(project.feeds)
    for got, want in zip(preview.feeds, project.feeds, strict=True):
        assert got.target == want.target
        assert got.solids_tph == want.solids_tph
        assert got.water_tph == want.water_tph
    assert [m.source for m in preview.measurements] == [m.source for m in project.measurements]
    assert preview.measurements[0].passing_percent == project.measurements[0].passing_percent
    # a segunda alimentação do exemplo é só água: o aviso de soma zero é legítimo
    assert preview.warnings == ["A alimentação caixa.second tem soma zero de sólidos."]


def test_edited_cell_is_read_back() -> None:
    project = example_project()
    book = open_book(build_template(project))
    sheet = book["Alimentação"]
    sheet["B3"] = 123.5  # primeira classe da primeira alimentação
    preview = read_template(save(book), project)
    assert preview.feeds[0].solids_tph[0][0] == 123.5


def test_unmeasured_column_is_left_out() -> None:
    project = example_project()
    preview = read_template(build_template(project), project)
    assert preview.measurements == []


def test_measured_column_filled_in_excel_is_imported() -> None:
    project = example_project()
    book = open_book(build_template(project))
    sheet = book["Dados medidos"]
    column = next(c for c in sheet[1] if c.value == "ciclone.underflow").column
    for i in range(len(project.apertures_um)):
        sheet.cell(row=2 + i, column=column, value=100 - 10 * i)
    preview = read_template(save(book), project)
    assert preview.measurements[0].source == PortRef(unit="ciclone", port="underflow")
    assert preview.measurements[0].passing_percent[:2] == [100, 90]


def test_partial_measurement_column_names_the_cell() -> None:
    project = example_project()
    book = open_book(build_template(project))
    sheet = book["Dados medidos"]
    column = next(c for c in sheet[1] if c.value == "ciclone.underflow").column
    sheet.cell(row=2, column=column, value=100)
    with pytest.raises(ValueError, match="Dados medidos!"):
        read_template(save(book), project)


def test_rejects_workbook_without_meta() -> None:
    book = Workbook()
    with pytest.raises(ValueError, match="Planilha-modelo"):
        read_template(save(book), example_project())


def test_rejects_other_species_and_names_what_changed() -> None:
    project = example_project()
    data = build_template(project)
    project.species[0].id = "outro"
    with pytest.raises(ValueError, match="espécies"):
        read_template(data, project)


def test_rejects_other_apertures() -> None:
    project = example_project()
    data = build_template(project)
    project.apertures_um = [*project.apertures_um, 10.0]
    with pytest.raises(ValueError, match="malhas"):
        read_template(data, project)


def test_inserted_row_is_detected() -> None:
    project = example_project()
    book = open_book(build_template(project))
    book["Alimentação"].insert_rows(2)
    with pytest.raises(ValueError, match="Alimentação!"):
        read_template(save(book), project)


@pytest.mark.parametrize("bad", ["n/d", None, -1, float("nan")])
def test_bad_feed_cell_is_reported_with_its_address(bad: str | float | None) -> None:
    project = example_project()
    book = open_book(build_template(project))
    book["Alimentação"]["B3"] = bad
    with pytest.raises(ValueError, match=r"Alimentação!B3"):
        read_template(save(book), project)


def test_zero_feed_and_non_monotonic_passing_warn() -> None:
    project = example_project()
    book = open_book(build_template(project))
    sheet = book["Alimentação"]
    for row in range(3, 3 + len(project.apertures_um) + 1):
        sheet.cell(row=row, column=2, value=0)
    measured = book["Dados medidos"]
    col = next(c.column for c in measured[1] if c.value == "ciclone.underflow")
    for i, v in enumerate([50, 60, 40, 80, 90]):
        measured.cell(row=2 + i, column=col, value=v)
    warnings = read_template(save(book), project).warnings
    assert any("soma zero" in w for w in warnings)
    assert any("passante" in w for w in warnings)


@pytest.mark.parametrize(
    ("text", "value"),
    [("1,5", 1.5), ("1.5", 1.5), ("1.234,5", 1234.5), ("1,234.5", 1234.5), (" 2 ", 2.0), (3, 3.0)],
)
def test_parse_number_accepts_pt_br_and_en_us(text: object, value: float) -> None:
    assert parse_number(text) == value


@pytest.mark.parametrize("text", ["abc", "1.2.3", "1,2,3", "", None, "1e999", True])
def test_parse_number_rejects_garbage(text: object) -> None:
    with pytest.raises(ValueError, match="número"):
        parse_number(text)


def test_oversized_file_is_refused() -> None:
    with pytest.raises(ValueError, match="2 MB"):
        read_template(b"PK" + b"0" * MAX_BYTES, example_project())


def test_template_endpoint_returns_xlsx() -> None:
    response = client.post("/api/template", json=example_project().model_dump())
    assert response.status_code == 200
    assert response.content[:2] == b"PK"
    assert "attachment" in response.headers["content-disposition"]


def test_import_endpoint_returns_preview_without_changing_anything() -> None:
    project = example_project()
    body = {
        "project": project.model_dump(),
        "file_base64": base64.b64encode(build_template(project)).decode(),
    }
    response = client.post("/api/import/template", json=body)
    assert response.status_code == 200
    data = response.json()
    assert len(data["feeds"]) == len(project.feeds)
    assert data["feeds"][0]["total_solids_tph"] == pytest.approx(
        sum(sum(row) for row in project.feeds[0].solids_tph)
    )


def test_import_endpoint_reports_error_in_portuguese() -> None:
    project = example_project()
    body = {"project": project.model_dump(), "file_base64": base64.b64encode(b"nada").decode()}
    response = client.post("/api/import/template", json=body)
    assert response.status_code == 400
    assert "Excel" in str(response.json())


def test_import_endpoint_rejects_invalid_base64() -> None:
    body = {"project": example_project().model_dump(), "file_base64": "!!!"}
    assert client.post("/api/import/template", json=body).status_code == 400
