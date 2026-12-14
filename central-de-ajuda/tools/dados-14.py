"""Aula 14: gera a planilha de um "laboratório" (layout próprio) e uma com defeito, e confere a leitura.

Uso (na raiz do repositório): uv run python central-de-ajuda/tools/dados-14.py
Saídas em central-de-ajuda/projetos/ e a visualização HTML em central-de-ajuda/originais/14/.
"""

import base64
import html
import json
from pathlib import Path

from fastapi.testclient import TestClient
from openpyxl import Workbook

from coreminer.api import app

BASE = Path(__file__).resolve().parent.parent
OUT = BASE / "projetos"
ORIG = BASE / "originais" / "14"
client = TestClient(app, base_url="http://127.0.0.1")

project = client.get("/api/projects/example", params={"kind": "iron_ore"}).json()
species = [s["id"] for s in project["species"]]
assert species == ["hematita", "quartzo"], species

CLASSES = ["+25000", "-25000+12500", "-12500+6300", "-6300+2000", "-2000+1000",
           "-1000+500", "-500+150", "-150+45", "-45"]  # fmt: skip
QUARTZO = [2, 4, 6, 8, 7, 5, 4, 2, 1]
HEMATITA = [8, 14, 18, 20, 16, 12, 8, 5, 2]
assert len(CLASSES) == len(project["apertures_um"]) + 1

ROWS: list[list[object]] = [
    ["Relatório de amostragem: Laboratório X"],
    [],
    ["Faixa (µm)", "Quartzo (t/h)", "Hematita (t/h)"],
    *[[c, q, h] for c, q, h in zip(CLASSES, QUARTZO, HEMATITA, strict=True)],
]


def save(name: str, rows: list[list[object]]) -> bytes:
    book = Workbook()
    sheet = book.active
    assert sheet is not None
    sheet.title = "Lab"
    for row in rows:
        sheet.append(row)
    sheet.column_dimensions["A"].width = 24
    sheet.column_dimensions["B"].width = 16
    sheet.column_dimensions["C"].width = 16
    book.save(OUT / name)
    return (OUT / name).read_bytes()


good = save("14-planilha-laboratorio.xlsx", ROWS)
broken = [list(r) for r in ROWS]
broken[7][1] = "n/d"  # linha 8, coluna B
save("14-planilha-defeito.xlsx", broken)

body = {"project": project, "file_base64": base64.b64encode(good).decode()}
view = client.post("/api/import/inspect", json=body).json()
assert view["header_row"] == 3 and view["columns"] == {"hematita": 3, "quartzo": 2}, view
mapping = {
    "sheet": "Lab",
    "first_row": 4,
    "target": {"unit": "entrada", "port": "first"},
    "columns": view["columns"],
    "kind": "tph",
    "water_tph": 40,
}
preview = client.post("/api/import/mapped", json=body | {"mapping": mapping}).json()
feed = preview["feeds"][0]
assert [r[0] for r in feed["solids_tph"]] == HEMATITA, feed
assert [r[1] for r in feed["solids_tph"]] == QUARTZO, feed
bad = client.post(
    "/api/import/mapped",
    json={"project": project, "file_base64": base64.b64encode(OUT.joinpath("14-planilha-defeito.xlsx").read_bytes()).decode(), "mapping": mapping},
)
assert bad.status_code == 400 and "Lab!B8" in json.dumps(bad.json()), bad.text

ORIG.mkdir(parents=True, exist_ok=True)
tds = "".join(
    "<tr><th>{}</th>{}</tr>".format(
        r, "".join(f"<td>{html.escape('' if v is None else str(v))}</td>" for v in row)
    )
    for r, row in enumerate(ROWS, start=1)
)
(ORIG / "planilha.html").write_text(f'<h4>Lab</h4><table class="xl">{tds}</table>', encoding="utf8")
print(json.dumps({"total": feed["total_solids_tph"], "erro": bad.json()}, ensure_ascii=False))
