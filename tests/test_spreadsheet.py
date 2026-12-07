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
    result = simulate(project)
    result.streams[0].source.unit = "=HYPERLINK(1)"
    book = load_workbook(io.BytesIO(to_xlsx(project, result)))
    assert book.sheetnames == ["Correntes", "Passante (%)"]
    assert all(c.data_type != "f" for row in book["Correntes"].iter_rows() for c in row)
    text = to_csv(project, result).decode("utf-8-sig")
    assert "'=HYPERLINK(1)" in text
    assert ";100,0;40,0;" in text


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
