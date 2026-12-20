"""Importação da planilha do próprio usuário: o usuário indica quais colunas são quais espécies.

Sugere o mapeamento pelo nome do cabeçalho (sem IA) e lê uma alimentação para a mesma
conferência da planilha-modelo. Não altera o projeto.
"""

import difflib
import io
import unicodedata
from typing import Literal
from zipfile import BadZipFile

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import ParseError as XmlParseError
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException
from pydantic import BaseModel, Field

from coreminer.project import PortRef, Project
from coreminer.spreadsheet import validate_xlsx_zip
from coreminer.template import FeedPreview, ImportPreview, parse_number

PREVIEW_ROWS = 25
PREVIEW_COLS = 30


class SheetView(BaseModel):
    sheets: list[str]
    sheet: str
    rows: list[list[str]]  # primeiras linhas, em texto, para o usuário reconhecer a tabela
    header_row: int  # sugestão (1 = primeira linha)
    columns: dict[str, int | None]  # espécie -> coluna sugerida (1 = A)


class Mapping(BaseModel):
    sheet: str
    first_row: int = Field(ge=1)  # primeira linha de dados (1 = primeira linha da planilha)
    target: PortRef
    columns: dict[str, int] = Field(min_length=1)  # espécie -> coluna (1 = A)
    kind: Literal["tph", "percent"] = "tph"
    total_tph: float = Field(default=0, ge=0)  # só para kind="percent"
    water_tph: float = Field(default=0, ge=0)
    fine_first: bool = False  # as classes vêm da mais fina para a mais grossa


def _norm(text: object) -> str:
    plain = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return "".join(c for c in plain.casefold() if c.isalnum())


_MAX_ROWS = 2000
_MAX_COLS = 100


def _rows(data: bytes, sheet: str | None) -> tuple[list[str], str, list[list[object]]]:
    validate_xlsx_zip(data)
    try:
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    except (
        BadZipFile,
        InvalidFileException,
        KeyError,
        OSError,
        XmlParseError,
        DefusedXmlException,
    ) as error:
        raise ValueError("Arquivo Excel inválido") from error
    try:
        names = [n for n in book.sheetnames if not n.startswith("_")]
        if not names:
            raise ValueError("A planilha não tem abas visíveis")
        chosen = sheet or names[0]
        if chosen not in book.sheetnames:
            raise ValueError(f"A aba '{chosen}' não existe no arquivo")
        ws = book[chosen]
        rows: list[list[object]] = [
            list(r) for r in ws.iter_rows(max_row=_MAX_ROWS, max_col=_MAX_COLS, values_only=True)
        ]
    finally:
        book.close()
    return names, chosen, rows


def _suggest(rows: list[list[object]], species: list[str]) -> tuple[int, dict[str, int | None]]:
    """Linha de cabeçalho e colunas cujo texto mais se parece com cada espécie."""
    best_row, best_hits = 1, 0
    best_cols: dict[str, int | None] = {s: None for s in species}
    for r, row in enumerate(rows[:PREVIEW_ROWS], start=1):
        cols: dict[str, int | None] = {}
        for s in species:
            scores = [
                (difflib.SequenceMatcher(None, _norm(s), _norm(c)).ratio(), i)
                for i, c in enumerate(row[:PREVIEW_COLS], start=1)
                if isinstance(c, str) and _norm(c)
            ]
            top = max(scores, default=(0.0, 0))
            cols[s] = top[1] if top[0] >= 0.8 else None
        hits = sum(c is not None for c in cols.values())
        if hits > best_hits:
            best_row, best_hits, best_cols = r, hits, cols
    return best_row, best_cols


def inspect_sheet(data: bytes, project: Project, sheet: str | None = None) -> SheetView:
    names, chosen, rows = _rows(data, sheet)
    header, columns = _suggest(rows, [s.id for s in project.species])
    text = [
        ["" if c is None else str(c) for c in row[:PREVIEW_COLS]] for row in rows[:PREVIEW_ROWS]
    ]
    return SheetView(sheets=names, sheet=chosen, rows=text, header_row=header, columns=columns)


def read_mapped(data: bytes, project: Project, mapping: Mapping) -> ImportPreview:
    species = [s.id for s in project.species]
    if mapping.target not in [f.target for f in project.feeds]:
        raise ValueError(f"A alimentação {mapping.target.unit}.{mapping.target.port} não existe")
    unknown = [s for s in mapping.columns if s not in species]
    if unknown:
        raise ValueError(f"Espécie desconhecida no mapeamento: {', '.join(unknown)}")
    if mapping.kind == "percent" and mapping.total_tph <= 0:
        raise ValueError("Informe a vazão total de sólidos (t/h) para usar valores em %")
    _, sheet, rows = _rows(data, mapping.sheet)
    n_classes = len(project.apertures_um) + 1
    last = mapping.first_row + n_classes - 1
    if last > len(rows):
        raise ValueError(
            f"A planilha tem {len(rows)} linhas, mas as {n_classes} classes do projeto "
            f"terminariam na linha {last}"
        )
    solids: list[list[float]] = []
    for r in range(mapping.first_row, last + 1):
        line: list[float] = []
        for s in species:
            col = mapping.columns.get(s)
            if col is None:
                line.append(0.0)
                continue
            raw = rows[r - 1][col - 1] if col - 1 < len(rows[r - 1]) else None
            where = f"{sheet}!{get_column_letter(col)}{r}"
            try:
                value = parse_number(raw)
            except ValueError:
                raise ValueError(f"{where}: esperado um número, veio '{raw or ''}'") from None
            if value < 0:
                raise ValueError(f"{where}: o valor {value:g} deve ser maior ou igual a 0")
            line.append(value)
        solids.append(line)
    if mapping.fine_first:
        solids.reverse()
    warnings: list[str] = []
    if mapping.kind == "percent":
        percent = sum(sum(r) for r in solids)
        if abs(percent - 100) > 0.5:
            warnings.append(f"Os valores somam {percent:g} %, não 100 %; confira as colunas.")
        solids = [[v * mapping.total_tph / 100 for v in r] for r in solids]
    total = sum(sum(r) for r in solids)
    missing = [s for s in species if s not in mapping.columns]
    if missing:
        warnings.append(f"Sem coluna para: {', '.join(missing)} (ficam em zero).")
    feed = FeedPreview(
        target=mapping.target,
        solids_tph=solids,
        water_tph=mapping.water_tph,
        total_solids_tph=total,
    )
    return ImportPreview(feeds=[feed], measurements=[], warnings=warnings)
