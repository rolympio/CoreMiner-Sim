import base64
import io

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook

from coreminer.api import app
from coreminer.example import iron_ore_project
from coreminer.mapping import Mapping, inspect_sheet, read_mapped
from coreminer.project import PortRef

client = TestClient(app, base_url="http://127.0.0.1")
PROJECT = iron_ore_project()
SPECIES = [s.id for s in PROJECT.species]
N = len(PROJECT.apertures_um) + 1
TARGET = PROJECT.feeds[0].target


def lab_sheet(*, rows: int = N, text_cell: bool = False) -> bytes:
    """Planilha de laboratório: cabeçalho na linha 3, colunas fora de ordem."""
    book = Workbook()
    sheet = book.active
    assert sheet is not None
    sheet.title = "Lab"
    sheet["A1"] = "Relatório do laboratório X"
    sheet.append([])
    sheet.append(["Classe", *reversed([s.upper() for s in SPECIES])])
    for i in range(rows):
        sheet.append([f"c{i}", *[1.0 + i + j for j in range(len(SPECIES))]])
    if text_cell:
        sheet["B5"] = "n/d"
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def mapping(**over: object) -> Mapping:
    cols = {s: len(SPECIES) - i + 1 for i, s in enumerate(SPECIES)}  # reversed order
    base: dict[str, object] = {"sheet": "Lab", "first_row": 4, "target": TARGET, "columns": cols}
    return Mapping.model_validate(base | over)


def test_inspect_suggests_columns_by_header_name() -> None:
    view = inspect_sheet(lab_sheet(), PROJECT)
    assert view.sheet == "Lab"
    assert view.header_row == 3
    assert view.columns == {s: len(SPECIES) - i + 1 for i, s in enumerate(SPECIES)}
    assert view.rows[0][0] == "Relatório do laboratório X"


def test_read_mapped_follows_the_chosen_columns() -> None:
    preview = read_mapped(lab_sheet(), PROJECT, mapping())
    feed = preview.feeds[0]
    assert feed.target == TARGET
    assert len(feed.solids_tph) == N
    # primeira espécie está na última coluna: linha 4 -> 1 + 0 + (n-1)
    assert feed.solids_tph[0][0] == pytest.approx(1.0 + len(SPECIES) - 1)
    assert feed.total_solids_tph == pytest.approx(sum(map(sum, feed.solids_tph)))


def test_fine_first_reverses_the_classes() -> None:
    normal = read_mapped(lab_sheet(), PROJECT, mapping()).feeds[0].solids_tph
    flipped = read_mapped(lab_sheet(), PROJECT, mapping(fine_first=True)).feeds[0].solids_tph
    assert flipped == normal[::-1]


def test_percent_scales_to_total_and_warns_when_not_100() -> None:
    preview = read_mapped(lab_sheet(), PROJECT, mapping(kind="percent", total_tph=50))
    assert preview.feeds[0].total_solids_tph == pytest.approx(
        sum(sum(r) for r in read_mapped(lab_sheet(), PROJECT, mapping()).feeds[0].solids_tph) / 2
    )
    assert any("somam" in w for w in preview.warnings)


def test_percent_requires_total() -> None:
    with pytest.raises(ValueError, match="vazão total"):
        read_mapped(lab_sheet(), PROJECT, mapping(kind="percent"))


def test_error_names_the_cell() -> None:
    with pytest.raises(ValueError, match=r"Lab!B5: esperado um número, veio 'n/d'"):
        read_mapped(lab_sheet(text_cell=True), PROJECT, mapping())


def test_too_few_rows_is_explained() -> None:
    with pytest.raises(ValueError, match="terminariam na linha"):
        read_mapped(lab_sheet(rows=3), PROJECT, mapping())


def test_unmapped_species_warns_and_is_zero() -> None:
    cols = {SPECIES[0]: 2}
    preview = read_mapped(lab_sheet(), PROJECT, mapping(columns=cols))
    assert any("Sem coluna" in w for w in preview.warnings)
    assert all(row[1] == 0 for row in preview.feeds[0].solids_tph)


def test_unknown_target_is_refused() -> None:
    with pytest.raises(ValueError, match="não existe"):
        read_mapped(lab_sheet(), PROJECT, mapping(target=PortRef(unit="x", port="y")))


def test_api_roundtrip() -> None:
    body = {
        "project": PROJECT.model_dump(mode="json"),
        "file_base64": base64.b64encode(lab_sheet()).decode(),
    }
    view = client.post("/api/import/inspect", json=body)
    assert view.status_code == 200
    assert view.json()["header_row"] == 3
    done = client.post(
        "/api/import/mapped", json=body | {"mapping": mapping().model_dump(mode="json")}
    )
    assert done.status_code == 200
    assert len(done.json()["feeds"][0]["solids_tph"]) == N
