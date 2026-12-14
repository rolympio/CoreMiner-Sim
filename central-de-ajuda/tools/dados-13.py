"""Aula 13: gera, com o próprio código do app, a planilha-modelo, uma versão preenchida e uma com linha inserida.

Uso (na raiz do repositório): uv run python central-de-ajuda/tools/dados-13.py
Saídas em central-de-ajuda/projetos/ e a visualização HTML da planilha em central-de-ajuda/originais/13/.
"""

import html
import io
import json
from pathlib import Path

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from coreminer.api import app

OUT = Path(__file__).resolve().parent.parent / "projetos"
ORIG = Path(__file__).resolve().parent.parent / "originais" / "13"
client = TestClient(app, base_url="http://127.0.0.1")

project = client.get("/api/projects/example", params={"kind": "grinding"}).json()
template = client.post("/api/template", json=project)
assert template.status_code == 200, template.text
(OUT / "13-planilha-modelo.xlsx").write_bytes(template.content)

FEED = [12, 25, 40, 45, 30, 20]  # t/h por faixa, da mais grossa ao fundo
UNDERFLOW = [99, 92, 75, 50, 32]  # % passante em cada malha


def edited() -> bytes:
    book = load_workbook(io.BytesIO(template.content))
    sheet = book["Alimentação"]
    for i, value in enumerate(FEED):
        sheet.cell(row=3 + i, column=2, value=value)
    measured = book["Dados medidos"]
    col = next(c.column for c in measured[1] if c.value == "ciclone.underflow")
    for i, value in enumerate(UNDERFLOW):
        measured.cell(row=2 + i, column=col, value=value)
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


(OUT / "13-planilha-preenchida.xlsx").write_bytes(edited())

book = load_workbook(io.BytesIO(edited()))
book["Alimentação"].insert_rows(2)
buffer = io.BytesIO()
book.save(buffer)
(OUT / "13-planilha-linha-inserida.xlsx").write_bytes(buffer.getvalue())

# Verificação: a planilha preenchida volta com os números digitados.
body = {"project": project, "file_base64": __import__("base64").b64encode(edited()).decode()}
preview = client.post("/api/import/template", json=body).json()
first = preview["feeds"][0]
assert [row[0] for row in first["solids_tph"]] == FEED, first
assert preview["measurements"][0]["passing_percent"] == UNDERFLOW, preview["measurements"]


def sheet_html(name: str, rows: list[list[object]], fills: dict[tuple[int, int], str]) -> str:
    cells = []
    for r, row in enumerate(rows, start=1):
        tds = "".join(
            f'<td style="background:{fills.get((r, c), "#fff")}">{html.escape("" if v is None else str(v))}</td>'
            for c, v in enumerate(row, start=1)
        )
        cells.append(f"<tr><th>{r}</th>{tds}</tr>")
    return f'<h4>{html.escape(name)}</h4><table class="xl">{"".join(cells)}</table>'


ORIG.mkdir(parents=True, exist_ok=True)
view = load_workbook(io.BytesIO(edited()))
parts = []
for name in ("Alimentação", "Dados medidos"):
    sheet = view[name]
    rows = [list(r) for r in sheet.iter_rows(values_only=True)]
    fills = {
        (c.row, c.column): "#FFF2CC"
        for row in sheet.iter_rows()
        for c in row
        if c.fill and c.fill.fgColor and c.fill.fgColor.rgb == "00FFF2CC"
    }
    parts.append(sheet_html(name, rows[:10] if name == "Alimentação" else rows, fills))
(ORIG / "planilha.html").write_text("".join(parts), encoding="utf8")
print(json.dumps({"alimentacao_first": FEED, "underflow": UNDERFLOW, "avisos": preview["warnings"]}, ensure_ascii=False))
