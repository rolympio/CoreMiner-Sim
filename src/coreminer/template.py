"""Planilha-modelo de dados: alimentação e granulometria medida.

O modelo sai preenchido com os dados atuais do projeto; serve para exportar, editar e reimportar.
A aba oculta `_meta` guarda o desenho da planilha (espécies, malhas, alimentações e saídas).
A leitura confere esse desenho com o projeto aberto e com o texto dos títulos, para detectar
linhas inseridas ou apagadas.
"""

import contextlib
import io
import itertools
import json
import math
from collections.abc import Sequence
from typing import Any
from zipfile import BadZipFile

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import ParseError as XmlParseError
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.worksheet import Worksheet
from pydantic import BaseModel

from coreminer.project import PortRef, Project, simulate
from coreminer.solver.fixed_point import ConvergenceError
from coreminer.spreadsheet import validate_xlsx_zip

TEMPLATE_ID = "coreminer-planilha-modelo"
TEMPLATE_VERSION = 1
FEED_SHEET = "Alimentação"
MEASURED_SHEET = "Dados medidos"
META_SHEET = "_meta"
HELP_SHEET = "Leia-me"

_INPUT = PatternFill("solid", fgColor="FFF2CC")
_BOLD = Font(bold=True)


class FeedPreview(BaseModel):
    target: PortRef
    solids_tph: list[list[float]]
    water_tph: float
    total_solids_tph: float


class MeasurementPreview(BaseModel):
    source: PortRef
    passing_percent: list[float]


class ImportPreview(BaseModel):
    feeds: list[FeedPreview]
    measurements: list[MeasurementPreview]
    warnings: list[str] = []


def parse_number(value: object) -> float:
    """Número do Excel ou texto pt-BR ('1.234,5') ou en-US ('1,234.5'); rejeita o resto."""
    if isinstance(value, bool) or value is None:
        raise ValueError("número esperado")
    if isinstance(value, int | float):
        number = float(value)
    else:
        text = str(value).strip().replace(" ", "")
        if "," in text and "." in text:
            decimal = "," if text.rfind(",") > text.rfind(".") else "."
            thousands = "." if decimal == "," else ","
            if text.count(decimal) != 1:
                raise ValueError("número esperado")
            text = text.replace(thousands, "").replace(decimal, ".")
        elif text.count(",") > 1 or text.count(".") > 1:
            raise ValueError("número esperado")
        else:
            text = text.replace(",", ".")
        try:
            number = float(text)
        except ValueError:
            raise ValueError("número esperado") from None
    if not math.isfinite(number):
        raise ValueError("número esperado")
    return number


def _class_labels(apertures_um: Sequence[float]) -> list[str]:
    def fmt(a: float) -> str:
        return f"{a:g}"

    labels = [f"+{fmt(apertures_um[0])} µm"]
    labels += [f"-{fmt(a)}+{fmt(b)} µm" for a, b in itertools.pairwise(apertures_um)]
    labels.append(f"-{fmt(apertures_um[-1])} µm")
    return labels


def _output_ports(project: Project) -> list[PortRef]:
    """Saídas onde dá para medir a granulometria: as do cálculo e as que já têm medida."""
    ports: list[PortRef] = []
    # projeto ainda incompleto: só as saídas que já têm medida
    with contextlib.suppress(ValueError, ConvergenceError):
        ports = [s.source for s in simulate(project).streams]
    for m in project.measurements:
        if m.source not in ports:
            ports.append(m.source)
    return sorted(ports, key=lambda p: (p.unit, p.port))


def _key(port: PortRef) -> str:
    return f"{port.unit}.{port.port}"


def _note(sheet: Worksheet, rows: list[str]) -> None:
    for i, text in enumerate(rows, start=1):
        sheet.cell(row=i, column=1, value=text)
    sheet["A1"].font = Font(bold=True, size=14)
    sheet.column_dimensions["A"].width = 110
    for row in sheet.iter_rows():
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")


def build_template(project: Project) -> bytes:
    n_classes = len(project.apertures_um) + 1
    species = [s.id for s in project.species]
    book = Workbook()

    book.remove(book.worksheets[0])
    help_sheet = book.create_sheet(HELP_SHEET)
    _note(
        help_sheet,
        [
            "Planilha-modelo do CoreMiner Sim",
            "1. Preencha só as células amarelas, nas abas 'Alimentação' e 'Dados medidos'.",
            "2. Não insira nem apague linhas ou colunas, e não renomeie as abas: o programa lê "
            "pela posição.",
            "3. Alimentação: sólidos em t/h por classe de tamanho e por espécie; água em t/h.",
            "4. Dados medidos: passante acumulado (%) em cada malha. Deixe a coluna em branco se "
            "não mediu.",
            "5. Salve o arquivo e use 'Importar dados' no CoreMiner Sim. O programa mostra o que "
            "entendeu e só aplica depois que você confirmar.",
            "Atenção: a planilha já vem com os valores atuais do projeto. Se forem os valores de "
            "exemplo, eles são demonstrativos, não dados reais.",
        ],
    )

    feeds = book.create_sheet(FEED_SHEET)
    positive = DataValidation(
        type="decimal", operator="greaterThanOrEqual", formula1="0", allow_blank=False
    )
    positive.error = "Informe um número maior ou igual a zero."
    feeds.add_data_validation(positive)
    labels = _class_labels(project.apertures_um)
    layout_feeds: list[dict[str, Any]] = []
    row = 1
    for feed in project.feeds:
        layout_feeds.append({"unit": feed.target.unit, "port": feed.target.port, "row": row})
        feeds.cell(row=row, column=1, value=f"Alimentação: {_key(feed.target)}").font = _BOLD
        feeds.cell(row=row + 1, column=1, value="Classe de tamanho").font = _BOLD
        for j, sid in enumerate(species):
            feeds.cell(row=row + 1, column=2 + j, value=sid).font = _BOLD
        for i in range(n_classes):
            feeds.cell(row=row + 2 + i, column=1, value=labels[i])
            for j in range(len(species)):
                cell = feeds.cell(row=row + 2 + i, column=2 + j, value=feed.solids_tph[i][j])
                cell.fill = _INPUT
                positive.add(cell)
        water_row = row + 2 + n_classes
        feeds.cell(row=water_row, column=1, value="Água (t/h)").font = _BOLD
        water = feeds.cell(row=water_row, column=2, value=feed.water_tph)
        water.fill = _INPUT
        positive.add(water)
        row = water_row + 2
    feeds.column_dimensions["A"].width = 28
    for j in range(len(species)):
        feeds.column_dimensions[get_column_letter(2 + j)].width = 16

    measured = book.create_sheet(MEASURED_SHEET)
    percent = DataValidation(
        type="decimal", operator="between", formula1="0", formula2="100", allow_blank=True
    )
    percent.error = "Informe a % passante, entre 0 e 100."
    measured.add_data_validation(percent)
    ports = _output_ports(project)
    existing = {_key(m.source): m.passing_percent for m in project.measurements}
    measured.cell(row=1, column=1, value="Abertura (µm)").font = _BOLD
    for i, aperture in enumerate(project.apertures_um):
        measured.cell(row=2 + i, column=1, value=aperture)
    layout_measured: list[dict[str, Any]] = []
    for k, port in enumerate(ports):
        col = 2 + k
        layout_measured.append({"unit": port.unit, "port": port.port, "col": col})
        measured.cell(row=1, column=col, value=_key(port)).font = _BOLD
        for i in range(len(project.apertures_um)):
            value = existing.get(_key(port), [None] * len(project.apertures_um))[i]
            cell = measured.cell(row=2 + i, column=col, value=value)
            cell.fill = _INPUT
            percent.add(cell)
        measured.column_dimensions[get_column_letter(col)].width = 22
    measured.column_dimensions["A"].width = 16

    meta = book.create_sheet(META_SHEET)
    meta["A1"] = TEMPLATE_ID
    meta["A2"] = TEMPLATE_VERSION
    meta["A3"] = json.dumps(
        {
            "species": species,
            "apertures_um": list(project.apertures_um),
            "feeds": layout_feeds,
            "measured": layout_measured,
        },
        ensure_ascii=False,
    )
    meta.sheet_state = "hidden"

    for sheet in (feeds, measured):
        for cells in sheet.iter_rows():
            for cell in cells:
                if isinstance(cell.value, str):
                    cell.data_type = "s"  # nomes começando com "=" não viram fórmula

    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


_MAX_ROWS = 2000
_MAX_COLS = 100


def _sheet_rows(book: Any, name: str) -> list[list[object]]:
    if name not in book.sheetnames:
        raise ValueError(
            f"A aba '{name}' não existe. Use a planilha-modelo gerada pelo CoreMiner Sim."
        )
    ws = book[name]
    return [list(r) for r in ws.iter_rows(max_row=_MAX_ROWS, max_col=_MAX_COLS, values_only=True)]


def _at(rows: list[list[object]], row: int, col: int) -> object:
    """Célula (linha e coluna a partir de 1)."""
    if row - 1 < len(rows) and col - 1 < len(rows[row - 1]):
        return rows[row - 1][col - 1]
    return None


def _addr(sheet: str, row: int, col: int) -> str:
    return f"{sheet}!{get_column_letter(col)}{row}"


def _num(
    rows: list[list[object]],
    sheet: str,
    row: int,
    col: int,
    *,
    minimum: float,
    maximum: float | None = None,
) -> float:
    where = _addr(sheet, row, col)
    try:
        value = parse_number(_at(rows, row, col))
    except ValueError:
        raise ValueError(
            f"{where}: esperado um número, veio '{_at(rows, row, col) or ''}'"
        ) from None
    if value < minimum or (maximum is not None and value > maximum):
        limit = (
            f"entre {minimum:g} e {maximum:g}"
            if maximum is not None
            else f"maior ou igual a {minimum:g}"
        )
        raise ValueError(f"{where}: o valor {value:g} deve ser {limit}")
    return value


def _read_meta(book: Any) -> dict[str, Any]:
    if META_SHEET not in book.sheetnames:
        raise ValueError(
            "Esta planilha não foi gerada pelo CoreMiner Sim (falta a aba de controle). Use "
            "'Planilha-modelo' para gerar uma."
        )
    meta = _sheet_rows(book, META_SHEET)
    if _at(meta, 1, 1) != TEMPLATE_ID:
        raise ValueError(
            "Esta planilha não é uma planilha-modelo do CoreMiner Sim. Use 'Planilha-modelo' "
            "para gerar uma."
        )
    if _at(meta, 2, 1) != TEMPLATE_VERSION:
        raise ValueError("Esta planilha-modelo é de outra versão do programa. Gere uma nova.")
    try:
        layout = json.loads(str(_at(meta, 3, 1)))
    except json.JSONDecodeError:
        raise ValueError("A aba de controle da planilha está danificada. Gere uma nova.") from None
    return dict(layout)


def read_template(data: bytes, project: Project) -> ImportPreview:
    """Lê a planilha preenchida e devolve o que seria importado. Não altera o projeto."""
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
        layout = _read_meta(book)
        feed_rows = _sheet_rows(book, FEED_SHEET)
        measured_rows = _sheet_rows(book, MEASURED_SHEET)
    finally:
        book.close()

    species = [s.id for s in project.species]
    if layout.get("species") != species:
        raise ValueError(
            f"As espécies do projeto mudaram desde que a planilha foi gerada (planilha: "
            f"{layout.get('species')}, projeto: {species}). Gere uma nova."
        )
    if layout.get("apertures_um") != list(project.apertures_um):
        raise ValueError(
            "As malhas (aberturas) do projeto mudaram desde que a planilha foi gerada. Gere uma "
            "nova."
        )

    n_classes = len(project.apertures_um) + 1
    warnings: list[str] = []
    known = {_key(f.target) for f in project.feeds}
    feeds: list[FeedPreview] = []
    for block in layout["feeds"]:
        target = PortRef(unit=block["unit"], port=block["port"])
        if _key(target) not in known:
            warnings.append(
                f"A alimentação {_key(target)} não existe mais no projeto; foi ignorada."
            )
            continue
        top = int(block["row"])
        if _at(feed_rows, top, 1) != f"Alimentação: {_key(target)}":
            raise ValueError(
                f"{_addr(FEED_SHEET, top, 1)}: o título da alimentação mudou de lugar. Não insira "
                f"nem apague linhas."
            )
        if _at(feed_rows, top + 1, 2) != species[0]:
            raise ValueError(
                f"{_addr(FEED_SHEET, top + 1, 2)}: o cabeçalho das espécies mudou de lugar. Não "
                f"insira nem apague linhas ou colunas."
            )
        solids = [
            [
                _num(feed_rows, FEED_SHEET, top + 2 + i, 2 + j, minimum=0)
                for j in range(len(species))
            ]
            for i in range(n_classes)
        ]
        water_row = top + 2 + n_classes
        if _at(feed_rows, water_row, 1) != "Água (t/h)":
            raise ValueError(
                f"{_addr(FEED_SHEET, water_row, 1)}: a linha de água mudou de lugar. Não insira "
                f"nem apague linhas."
            )
        water = _num(feed_rows, FEED_SHEET, water_row, 2, minimum=0)
        total = sum(sum(r) for r in solids)
        if total == 0 and water == 0:
            warnings.append(f"A alimentação {_key(target)} está vazia (sólidos e água em zero).")
        feeds.append(
            FeedPreview(target=target, solids_tph=solids, water_tph=water, total_solids_tph=total)
        )

    measurements: list[MeasurementPreview] = []
    n = len(project.apertures_um)
    for column in layout["measured"]:
        source = PortRef(unit=column["unit"], port=column["port"])
        col = int(column["col"])
        if _at(measured_rows, 1, col) != _key(source):
            raise ValueError(
                f"{_addr(MEASURED_SHEET, 1, col)}: o cabeçalho da coluna mudou de lugar. Não "
                f"insira nem apague colunas."
            )
        cells = [_at(measured_rows, 2 + i, col) for i in range(n)]
        if all(c in (None, "") for c in cells):
            continue  # coluna em branco: não medido
        passing = [
            _num(measured_rows, MEASURED_SHEET, 2 + i, col, minimum=0, maximum=100)
            for i in range(n)
        ]
        # as aberturas vão da maior para a menor: o passante só pode diminuir
        if any(b > a for a, b in itertools.pairwise(passing)):
            warnings.append(
                f"A % passante de {_key(source)} não diminui da malha maior para a menor; confira "
                f"a coluna."
            )
        measurements.append(MeasurementPreview(source=source, passing_percent=passing))
    return ImportPreview(feeds=feeds, measurements=measurements, warnings=warnings)
