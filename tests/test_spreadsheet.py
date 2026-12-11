import io

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook

from coreminer.api import app
from coreminer.example import example_project
from coreminer.project import simulate
from coreminer.spreadsheet import MAX_BYTES, read_feed_table, to_csv, to_xlsx

client = TestClient(app, base_url="http://127.0.0.1")


def xlsx(rows: list[list[object]]) -> bytes:
    book = Workbook()
    for row in rows:
        book.worksheets[0].append(row)
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


@pytest.mark.parametrize(
    "data",
    [
        "classe;a;b\n+100;1,5;2\nfundo;3;4\n".encode("cp1252"),
        b"a,b\n1.5,2\n3,4\n",
        b"\xef\xbb\xbfa\tb\n1,5\t2\n3\t4\n",
        xlsx([["classe", "a", "b"], ["+100", 1.5, 2], ["fundo", 3, 4]]),
    ],
)
def test_reads_feed_from_csv_and_excel(data: bytes) -> None:
    assert read_feed_table(data, ["a", "b"], 2) == [[1.5, 2], [3, 4]]


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"", "vazia"),
        (b"x\n1\n2\n", "ausentes"),
        (b"a\n1\n", "linhas"),
        (b"a\n1\nz\n", "num"),
        (b"PK\x03\x04lixo", "Excel"),
        (b"a" * (MAX_BYTES + 1), "2 MB"),
    ],
)
def test_rejects_bad_files(data: bytes, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        read_feed_table(data, ["a"], 2)


def test_export_keeps_numbers_and_never_creates_formulas() -> None:
    project = example_project()
    project.name = "=1+1"
    result = simulate(project)
    assert {"moinho", "ciclone"} <= set(result.example_units)
    result.streams[0].source.unit = "=HYPERLINK(1)"
    result.warnings.append("+ALERTA")
    project.units[0].model_sha256 = "abc123"

    book = load_workbook(io.BytesIO(to_xlsx(project, result)))
    assert book.sheetnames == [
        "Resumo e Avisos",
        "Correntes",
        "Passante (%)",
        "Indicadores por Equipamento",
        "Parâmetros",
    ]
    for sheet in book.worksheets:
        assert all(c.data_type != "f" for row in sheet.iter_rows() for c in row)

    summary = {row[0]: row[1] for row in book["Resumo e Avisos"].iter_rows(values_only=True)}
    assert summary["Projeto"] == "=1+1"
    assert summary["Estado de validação"] == "Modelo não calibrado nem validado em planta."
    assert "moinho" in str(summary["Equipamentos com valores de exemplo"])
    assert summary["Aviso"] == "+ALERTA"

    indicators = list(book["Indicadores por Equipamento"].iter_rows(values_only=True))
    assert any(row[0] == "ciclone" and row[1] == "d50 efetivo (µm)" for row in indicators)
    assert any(row[0] == "moinho" and row[1] == "Erro de balanço (t/h)" for row in indicators)

    params_rows = list(book["Parâmetros"].iter_rows(values_only=True))
    assert any(row[0] == "misturador" and row[3] == "abc123" for row in params_rows)
    assert any(row[0] == "ciclone" and row[4] == "d50c_um" and row[5] == 125 for row in params_rows)

    text = to_csv(project, result).decode("utf-8-sig")
    assert "'=1+1" in text
    assert "'=HYPERLINK(1)" in text
    assert "'+ALERTA" in text
    assert ";100,0;40,0;" in text
    assert "Indicadores por Equipamento" in text
    assert "Parâmetros" in text


def test_export_handles_empty_warnings_and_default_params() -> None:
    project = example_project()
    project.units[0].params = {}
    result = simulate(project)
    assert result.warnings == []
    book = load_workbook(io.BytesIO(to_xlsx(project, result)))
    summary = {row[0]: row[1] for row in book["Resumo e Avisos"].iter_rows(values_only=True)}
    assert summary["Aviso"] == "Nenhum"
    params_rows = list(book["Parâmetros"].iter_rows(values_only=True))
    assert any(row[0] == "misturador" and row[4] == "(padrão)" for row in params_rows)


def test_simulate_builds_units_once(monkeypatch: pytest.MonkeyPatch) -> None:
    import coreminer.project as project_module

    calls = 0
    real_build = project_module.build_units

    def counted(project: object) -> object:
        nonlocal calls
        calls += 1
        return real_build(project)  # type: ignore[arg-type]

    monkeypatch.setattr(project_module, "build_units", counted)
    result = simulate(example_project())
    assert calls == 1
    assert "moinho" in result.example_units


def test_api_import_and_export() -> None:
    project = example_project().model_dump()
    for kind, start in (("xlsx", b"PK"), ("csv", b"\xef\xbb\xbf")):
        response = client.post(f"/api/export/{kind}", json=project)
        assert response.status_code == 200
        assert response.content.startswith(start)
    assert client.post("/api/export/pdf", json=project).status_code == 422
    response = client.post(
        "/api/import/feed",
        params={"species": ["a"], "n_classes": 2},
        content=b"a\n1\n2\n",
        headers={"content-type": "application/octet-stream"},
    )
    assert response.json() == [[1.0], [2.0]]
