"""Importação de alimentação e exportação de resultados em CSV ou Excel."""

import csv
import io
import json
import math
from collections.abc import Sequence
from datetime import UTC, datetime
from importlib.metadata import version
from zipfile import BadZipFile, ZipFile

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import ParseError as XmlParseError
from openpyxl import Workbook, load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from coreminer.equipment import load_equipment_types
from coreminer.project import Project, SimulationResult, StreamResult

MAX_BYTES = 2_000_000
_MAX_ZIP_ENTRIES = 200
_MAX_ZIP_UNCOMPRESSED_BYTES = 20_000_000
_MAX_ZIP_RATIO = 100.0
_MAX_ROWS = 200
Cell = str | float | None


def validate_xlsx_zip(data: bytes) -> None:
    """Inspeciona o contêiner ZIP de um .xlsx contra Zip-Bomb antes do openpyxl."""
    if len(data) > MAX_BYTES:
        raise ValueError("Arquivo maior que 2 MB")
    try:
        with ZipFile(io.BytesIO(data)) as archive:
            infos = archive.infolist()
            if len(infos) > _MAX_ZIP_ENTRIES:
                raise ValueError("Arquivo Excel inválido: excesso de entradas ZIP")
            total_uncompressed = 0
            for info in infos:
                total_uncompressed += info.file_size
                if total_uncompressed > _MAX_ZIP_UNCOMPRESSED_BYTES:
                    raise ValueError("Arquivo Excel rejeitado: tamanho descomprimido excessivo")
                if (
                    info.compress_size > 0
                    and (info.file_size / info.compress_size) > _MAX_ZIP_RATIO
                ):
                    raise ValueError("Arquivo Excel rejeitado: razão de compressão suspeita")
    except (BadZipFile, OSError) as error:
        raise ValueError("Arquivo Excel inválido") from error


STREAM_HEADER = [
    "Corrente",
    "Sólidos (t/h)",
    "Água (t/h)",
    "% sólidos",
    "Densidade da polpa (t/m³)",
    "P80",
]


def _rows_from_bytes(data: bytes) -> list[list[object]]:
    if len(data) > MAX_BYTES:
        raise ValueError("Arquivo maior que 2 MB")
    if data[:2] == b"PK":  # xlsx é um zip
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
            if not book.worksheets:
                raise ValueError("A planilha não possui abas")
            sheet = book.worksheets[0]
            rows: list[list[object]] = [
                list(row)
                for row in sheet.iter_rows(max_row=_MAX_ROWS, max_col=100, values_only=True)
            ]
        finally:
            book.close()
        return rows
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")  # CSV salvo pelo Excel em português
    first = text.split("\n", 1)[0]
    delimiter = next((d for d in (";", "\t") if d in first), ",")
    table: list[list[object]] = [
        list(r) for r in csv.reader(io.StringIO(text), delimiter=delimiter)
    ]
    return table[:_MAX_ROWS]


def _number(value: object) -> float:
    if isinstance(value, bool):
        raise ValueError("Valor booleano não é número válido")
    if isinstance(value, int | float):
        num = float(value)
    else:
        num = float(str(value).strip().replace(",", "."))
    if not math.isfinite(num):
        raise ValueError("Número não finito (NaN/Inf) não permitido")
    return num


def read_feed_table(data: bytes, species: Sequence[str], n_classes: int) -> list[list[float]]:
    """Cabeçalho com os nomes das espécies; uma linha por classe, da grossa ao fundo (t/h).

    Colunas extras (por exemplo, o nome da classe) são ignoradas.
    """
    rows = [r for r in _rows_from_bytes(data) if any(c not in (None, "") for c in r)]
    if not rows:
        raise ValueError("Planilha vazia")
    header = [str(c).strip() if c is not None else "" for c in rows[0]]
    missing = [s for s in species if s not in header]
    if missing:
        raise ValueError(f"Colunas ausentes no cabeçalho: {', '.join(missing)}")
    body = rows[1:]
    if len(body) != n_classes:
        raise ValueError(f"Esperadas {n_classes} linhas de classes, encontradas {len(body)}")
    columns = [header.index(s) for s in species]
    try:
        return [[_number(row[c]) for c in columns] for row in body]
    except (ValueError, IndexError) as error:
        raise ValueError("Há célula vazia ou não numérica na tabela") from error


def _stream_rows(result: SimulationResult) -> list[tuple[str, StreamResult]]:
    def name(s: StreamResult) -> str:
        return f"{s.source.unit} · {s.source.port}"

    return [(f"alimentação → {name(s)}", s) for s in result.feeds] + [
        (name(s) + (" (produto)" if s.is_product else ""), s) for s in result.streams
    ]


def _param_cell(value: object) -> Cell:
    if isinstance(value, bool):
        return "sim" if value else "não"
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False)


def _summary_table(project: Project, result: SimulationResult) -> list[list[Cell]]:
    rows: list[list[Cell]] = [
        ["Campo", "Valor"],
        ["Projeto", project.name],
        ["Data (UTC)", datetime.now(UTC).isoformat(timespec="seconds")],
        ["Versão do CoreMiner", version("coreminer")],
        ["Estado de validação", "Modelo não calibrado nem validado em planta."],
        ["Iterações do reciclo", float(result.iterations)],
        ["Erro de balanço global (t/h)", result.global_residual_tph],
        [
            "Equipamentos com valores de exemplo",
            ", ".join(result.example_units) if result.example_units else "Nenhum",
        ],
    ]
    if result.warnings:
        rows.extend(["Aviso", message] for message in result.warnings)
    else:
        rows.append(["Aviso", "Nenhum"])
    return rows


def _indicators_table(result: SimulationResult) -> list[list[Cell]]:
    rows: list[list[Cell]] = [["Equipamento", "Indicador", "Valor"]]
    for uid, residual in result.unit_residual_tph.items():
        for label, value in result.unit_indicators.get(uid, {}).items():
            rows.append([uid, label, value])
        rows.append([uid, "Erro de balanço (t/h)", residual])
    return rows


def _parameters_table(project: Project) -> list[list[Cell]]:
    types = load_equipment_types()
    rows: list[list[Cell]] = [
        ["Equipamento", "Tipo", "Versão do modelo", "SHA-256", "Parâmetro", "Valor"]
    ]
    for unit in project.units:
        cls = types.get(unit.type)
        model_version = cls.version if cls is not None else ""
        sha = unit.model_sha256 or (getattr(cls, "sha256", "") if cls is not None else "")
        if not unit.params:
            rows.append([unit.id, unit.type, model_version, sha, "(padrão)", ""])
            continue
        for key, value in unit.params.items():
            rows.append([unit.id, unit.type, model_version, sha, key, _param_cell(value)])
    return rows


def _tables(project: Project, result: SimulationResult) -> dict[str, list[list[Cell]]]:
    rows = _stream_rows(result)
    # Mesma regra da tela: projetos com pelotamento usam cm.
    pellets = any(u.type.startswith("pelletizing.") for u in project.units)
    unit, per = ("cm", 10_000) if pellets else ("µm", 1)
    grades = [f"{species.id} (% nos sólidos)" for species in project.species]
    chemistry = ["Fe (%)", "SiO₂ (%)", "Recuperação de Fe (%)"]
    header = [*STREAM_HEADER[:-1], f"P80 ({unit})"]
    streams: list[list[Cell]] = [[*header, *grades, *chemistry]]
    streams += [
        [
            label,
            s.solids_tph,
            s.water_tph,
            s.solids_percent,
            s.pulp_density_t_m3,
            None if s.p80_um is None else s.p80_um / per,
            *[100 * m / s.solids_tph if s.solids_tph else None for m in s.solids_by_species_tph],
            s.fe_percent,
            s.sio2_percent,
            s.fe_recovery_percent,
        ]
        for label, s in rows
    ]
    passing: list[list[Cell]] = [[f"Abertura ({unit})", *[label for label, _ in rows]]]
    passing += [
        [
            aperture / per,
            *[None if s.passing_percent is None else s.passing_percent[i] for _, s in rows],
        ]
        for i, aperture in enumerate(project.apertures_um)
    ]
    return {
        "Resumo e Avisos": _summary_table(project, result),
        "Correntes": streams,
        "Passante (%)": passing,
        "Indicadores por Equipamento": _indicators_table(result),
        "Parâmetros": _parameters_table(project),
    }


def to_xlsx(project: Project, result: SimulationResult) -> bytes:
    book = Workbook()
    book.remove(book.worksheets[0])
    for title, table in _tables(project, result).items():
        sheet = book.create_sheet(title)
        for row in table:
            sheet.append(row)
        for cells in sheet.iter_rows():
            for cell in cells:
                if isinstance(cell.value, str):
                    cell.data_type = "s"  # nomes começando com "=" não viram fórmula
        sheet.column_dimensions["A"].width = 36
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def to_csv(project: Project, result: SimulationResult) -> bytes:
    """Padrão do Excel em português: ';', vírgula decimal e BOM."""

    def text(value: Cell) -> str:
        if value is None:
            return ""
        if isinstance(value, str):
            stripped = value.lstrip()
            dangerous = value.startswith(
                ("=", "+", "-", "@", "\t", "\r", "\n")
            ) or stripped.startswith(("=", "+", "-", "@"))
            return f"'{value}" if dangerous else value
        return repr(float(value)).replace(".", ",")

    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    for title, table in _tables(project, result).items():
        writer.writerow([text(title)])
        writer.writerows([[text(cell) for cell in row] for row in table])
        writer.writerow([])
    return buffer.getvalue().encode("utf-8-sig")
