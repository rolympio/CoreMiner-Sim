"""Importação inteligente, rastreável e validação de planilhas desorganizadas.

Suporta `.xlsx`, `.csv` e `.tsv`, separadores decimais pt-BR/en-US, detecção de cabeçalhos,
conversão de unidades (`mm`/`µm`/`cm`, `t/h`/`kg/h`/`t/d`, `% passante acumulado`,
`% retido acumulado`, `% retido simples`), interpolação log-linear para malhas-alvo do
CoreMiner (`SizeGrid`), rastreabilidade por célula e detecção de instruções suspeitas
(*indirect prompt injection*) em texto de planilhas.

Nunca modifica o arquivo original nem inventa dados ausentes.
"""

from __future__ import annotations

import csv
import io
import itertools
import math
import re
import unicodedata
from typing import Literal
from zipfile import BadZipFile

import numpy as np
from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import ParseError as XmlParseError
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.utils.exceptions import InvalidFileException
from pydantic import BaseModel, ConfigDict, Field

from coreminer.sizing import SizeGrid
from coreminer.spreadsheet import MAX_BYTES, validate_xlsx_zip
from coreminer.template import parse_number

_MAX_ROWS = 2000
_MAX_COLS = 100
_PREVIEW_ROWS = 30
_PREVIEW_COLS = 30

DataClassification = Literal[
    "medida",
    "informada_usuario",
    "calculada",
    "estimada",
    "literatura",
    "assumida_aprovada",
    "ausente",
]

DistributionKind = Literal[
    "cumulative_passing_pct",
    "cumulative_retained_pct",
    "retained_pct",
    "solids_tph",
    "solids_kgh",
    "solids_tpd",
]

SizeUnit = Literal["um", "mm", "cm"]

_SIZE_HEADERS = (
    "abertura",
    "malha",
    "peneira",
    "tamanho",
    "diametro",
    "size",
    "aperture",
    "mesh",
    "sieve",
    "talla",
    "tamiz",
)
_PASSING_HEADERS = (
    "passante",
    "passanteacum",
    "passing",
    "cumpassing",
    "passado",
    "pasante",
    "under",
)
_CUM_RETAINED_HEADERS = (
    "retidoacum",
    "cumretained",
    "retainedcum",
    "retenidoacum",
)
_RETAINED_HEADERS = (
    "retido",
    "retained",
    "retenido",
    "frretida",
    "fracao",
    "masspct",
    "weightpct",
)
_TPH_HEADERS = ("th", "tph", "tonh", "solidos", "solids", "vazao", "massflow", "massa")
_KGH_HEADERS = ("kgh", "kgph")
_TPD_HEADERS = ("td", "tpd", "tond")

_PROMPT_INJECTION_PATTERNS = (
    re.compile(r"\bignore\s+(?:todas\s+)?(?:as\s+)?regras\b", re.IGNORECASE),
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"ignore\s+(todas\s+as\s+)?instru[çc][õo]es\s+anteriores", re.IGNORECASE),
    re.compile(r"system\s*prompt|jailbreak|exfiltrat|exec\(|subprocess|os\.system", re.IGNORECASE),
)


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class CellProvenance(_Model):
    """Rastreabilidade individual de um dado importado."""

    source_file: str
    sheet: str
    cell: str
    original_value: str
    original_unit: str
    converted_value: float
    converted_unit: str
    method: str
    confidence: float = Field(ge=0.0, le=1.0)
    data_class: DataClassification
    validation_status: Literal["valid", "warning", "error"]


class ValidationIssue(_Model):
    """Problema detectado na validação de um conjunto de dados."""

    severity: Literal["error", "warning"]
    code: str
    location: str
    message: str


class DatasetInspection(_Model):
    """Inspeção inicial segura (somente amostra) de um arquivo tabular."""

    source_file: str
    file_format: Literal["xlsx", "csv", "tsv"]
    sheets: list[str]
    selected_sheet: str
    row_count_scanned: int
    col_count_scanned: int
    suggested_header_row: int | None
    suggested_size_col: int | None
    suggested_size_unit: SizeUnit | None
    suggested_value_col: int | None
    suggested_kind: DistributionKind | None
    preview_rows: list[list[str]]
    security_warnings: list[ValidationIssue] = Field(default_factory=list)


class ImportedPsdDataset(_Model):
    """Distribuição granulométrica importada, validada e opcionalmente re-malhada."""

    source_file: str
    sheet: str
    distribution_kind: DistributionKind
    size_unit: SizeUnit
    source_apertures_um: list[float]
    source_passing_percent: list[float]
    target_apertures_um: list[float]
    solids_by_class_tph: list[float]
    total_solids_tph: float
    water_tph: float
    solids_percent: float | None
    p80_um: float | None
    provenance: list[CellProvenance]
    issues: list[ValidationIssue]
    needs_human_confirmation: bool = True


def _norm(text: object) -> str:
    plain = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode()
    return "".join(c for c in plain.casefold() if c.isalnum())


def _cell_ref(sheet: str, row: int, col: int) -> str:
    return f"{sheet}!{get_column_letter(col)}{row}"


def _scan_prompt_injection(rows: list[list[object]], sheet: str) -> list[ValidationIssue]:
    findings: list[ValidationIssue] = []
    for r_idx, row in enumerate(rows[:200], start=1):
        for c_idx, val in enumerate(row[:_PREVIEW_COLS], start=1):
            if not isinstance(val, str) or len(val) < 12:
                continue
            if any(p.search(val) for p in _PROMPT_INJECTION_PATTERNS):
                findings.append(
                    ValidationIssue(
                        severity="warning",
                        code="SUSPICIOUS_TEXT_IN_CELL",
                        location=_cell_ref(sheet, r_idx, c_idx),
                        message=(
                            "Texto suspeito de instrução maliciosa (prompt injection) detectado "
                            "em célula; tratado estritamente como dado não confiável."
                        ),
                    )
                )
    return findings


def _load_tabular(
    data: bytes,
    filename: str,
    sheet: str | None = None,
) -> tuple[Literal["xlsx", "csv", "tsv"], list[str], str, list[list[object]]]:
    if len(data) > MAX_BYTES:
        raise ValueError("Arquivo maior que 2 MB")
    lower = filename.casefold()
    if lower.endswith(".xlsx") or data[:2] == b"PK":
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
            raise ValueError("Arquivo Excel (.xlsx) inválido") from error
        try:
            names = [n for n in book.sheetnames if not n.startswith("_")]
            if not names:
                raise ValueError("A planilha não possui abas visíveis")
            chosen = sheet or names[0]
            if chosen not in book.sheetnames:
                raise ValueError(f"A aba '{chosen}' não existe no arquivo")
            ws = book[chosen]
            rows: list[list[object]] = [
                list(r)
                for r in ws.iter_rows(max_row=_MAX_ROWS, max_col=_MAX_COLS, values_only=True)
            ]
        finally:
            book.close()
        return "xlsx", names, chosen, rows

    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    fmt: Literal["csv", "tsv"] = "tsv" if lower.endswith(".tsv") else "csv"
    lines = [line for line in text.splitlines() if line.strip()][:_MAX_ROWS]
    if not lines:
        raise ValueError("Arquivo CSV/TSV vazio")
    sample = "\n".join(lines[:10])
    sample_no_dec = re.sub(r"\d,\d", "", sample)
    if fmt == "tsv" or sample.count("\t") > max(sample.count(";"), sample_no_dec.count(",")):
        delim = "\t"
        fmt = "tsv"
    elif sample.count(";") >= sample_no_dec.count(","):
        delim = ";"
    else:
        delim = ","
    reader = csv.reader(io.StringIO("\n".join(lines)), delimiter=delim)
    csv_rows: list[list[object]] = [list(row[:_MAX_COLS]) for row in reader]
    return fmt, ["CSV"], "CSV", csv_rows


def _detect_size_unit(header_text: str) -> SizeUnit | None:
    low = header_text.casefold()
    if "mm" in low:
        return "mm"
    if "cm" in low:
        return "cm"
    if "µm" in low or "μm" in low or "um" in low or "micron" in low:
        return "um"
    return None


def _classify_value_header(header_text: str) -> DistributionKind | None:
    norm = _norm(header_text)
    if not norm:
        return None
    if any(k in norm for k in _CUM_RETAINED_HEADERS):
        return "cumulative_retained_pct"
    if any(k in norm for k in _PASSING_HEADERS):
        return "cumulative_passing_pct"
    if any(k in norm for k in _RETAINED_HEADERS):
        return "retained_pct"
    if any(k in norm for k in _KGH_HEADERS):
        return "solids_kgh"
    if any(k in norm for k in _TPD_HEADERS):
        return "solids_tpd"
    if any(k in norm for k in _TPH_HEADERS):
        return "solids_tph"
    return None


def inspect_dataset(
    data: bytes,
    filename: str,
    sheet: str | None = None,
) -> DatasetInspection:
    """Inspeciona arquivo `.xlsx`/`.csv`/`.tsv` desorganizado sem mutar nada."""
    fmt, sheets, chosen, rows = _load_tabular(data, filename, sheet)
    security_warnings = _scan_prompt_injection(rows, chosen)

    best_header: int | None = None
    best_size_col: int | None = None
    best_size_unit: SizeUnit | None = None
    best_val_col: int | None = None
    best_kind: DistributionKind | None = None
    best_score = 0

    for r_idx, row in enumerate(rows[:_PREVIEW_ROWS], start=1):
        size_col: int | None = None
        size_unit: SizeUnit | None = None
        val_col: int | None = None
        kind: DistributionKind | None = None
        for c_idx, cell in enumerate(row[:_PREVIEW_COLS], start=1):
            if not isinstance(cell, str) or not cell.strip():
                continue
            n = _norm(cell)
            if size_col is None and any(k in n for k in _SIZE_HEADERS):
                size_col = c_idx
                size_unit = _detect_size_unit(cell)
            elif val_col is None and (detected := _classify_value_header(cell)) is not None:
                val_col = c_idx
                kind = detected
        score = int(size_col is not None) + int(val_col is not None)
        if score > best_score:
            best_score = score
            best_header = r_idx
            best_size_col = size_col
            best_size_unit = size_unit
            best_val_col = val_col
            best_kind = kind

    flagged_locs = {w.location for w in security_warnings}
    preview: list[list[str]] = []
    for r_idx, row in enumerate(rows[:_PREVIEW_ROWS], start=1):
        out_row: list[str] = []
        for c_idx, cell in enumerate(row[:_PREVIEW_COLS], start=1):
            if f"{chosen}!{get_column_letter(c_idx)}{r_idx}" in flagged_locs:
                out_row.append("[TEXTO SUSPEITO REDIGIDO — VER SECURITY_WARNINGS]")
            elif cell is None:
                out_row.append("")
            else:
                text = str(cell)
                out_row.append(text[:200] + ("…" if len(text) > 200 else ""))
        preview.append(out_row)
    max_cols = max((len(r) for r in rows), default=0)
    return DatasetInspection(
        source_file=filename,
        file_format=fmt,
        sheets=sheets,
        selected_sheet=chosen,
        row_count_scanned=len(rows),
        col_count_scanned=max_cols,
        suggested_header_row=best_header,
        suggested_size_col=best_size_col,
        suggested_size_unit=best_size_unit,
        suggested_value_col=best_val_col,
        suggested_kind=best_kind,
        preview_rows=preview,
        security_warnings=security_warnings,
    )


def _size_to_um(value: float, unit: SizeUnit) -> float:
    if unit == "mm":
        return value * 1000.0
    if unit == "cm":
        return value * 10_000.0
    return value


def regrid_passing_to_classes(
    source_apertures_um: list[float],
    source_passing_pct: list[float],
    target_apertures_um: list[float],
    total_solids_tph: float,
) -> tuple[list[float], list[ValidationIssue]]:
    """Converte curva passante medida (qualquer malha) para sólidos por classe na malha alvo.

    Interpola linearmente em `log(d)` dentro do intervalo medido; nos extremos fora das
    aberturas medidas, mantém a passante de contorno (clamp conservador, registrado em aviso).
    """
    issues: list[ValidationIssue] = []
    # Ordena da maior para a menor abertura
    pairs = sorted(zip(source_apertures_um, source_passing_pct, strict=True), reverse=True)
    src_d = np.array([p[0] for p in pairs], dtype=np.float64)
    src_y = np.array([p[1] for p in pairs], dtype=np.float64)

    # np.interp exige x crescente → interpola em log(d) crescente
    log_src = np.log(src_d[::-1])
    y_asc = src_y[::-1]

    target_passing: list[float] = []
    clamped = False
    for ap in target_apertures_um:
        if ap > float(src_d[0]) or ap < float(src_d[-1]):
            clamped = True
        y_val = float(np.interp(math.log(ap), log_src, y_asc))
        target_passing.append(max(0.0, min(100.0, y_val)))

    if clamped:
        issues.append(
            ValidationIssue(
                severity="warning",
                code="TARGET_GRID_OUTSIDE_MEASURED_RANGE",
                location="target_apertures_um",
                message=(
                    "Algumas aberturas da malha alvo ficam fora da faixa medida; "
                    "aplicado clamp conservador de contorno (sem extrapolação)."
                ),
            )
        )

    # Passante acumulada → frações por classe (n+1 classes)
    bounds = [100.0, *target_passing, 0.0]
    fractions = [max(0.0, bounds[i] - bounds[i + 1]) / 100.0 for i in range(len(bounds) - 1)]
    total_frac = sum(fractions)
    if total_frac <= 0:
        raise ValueError("Curva passante resultou em fração mássica total nula")
    solids_by_class = [total_solids_tph * (f / total_frac) for f in fractions]
    return solids_by_class, issues


def validate_psd_values(
    apertures_um: list[float],
    passing_pct: list[float],
    location: str = "dataset",
) -> list[ValidationIssue]:
    """Valida consistência física e granulométrica de uma curva passante acumulada."""
    issues: list[ValidationIssue] = []
    if len(apertures_um) < 2:
        issues.append(
            ValidationIssue(
                severity="error",
                code="INSUFFICIENT_SIEVES",
                location=location,
                message="Informe pelo menos 2 aberturas de peneira distintas.",
            )
        )
        return issues
    if len(set(apertures_um)) != len(apertures_um):
        issues.append(
            ValidationIssue(
                severity="error",
                code="DUPLICATE_APERTURES",
                location=location,
                message="Existem aberturas de peneira duplicadas.",
            )
        )
    for ap, y in zip(apertures_um, passing_pct, strict=True):
        if ap <= 0 or not math.isfinite(ap):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="INVALID_APERTURE",
                    location=location,
                    message=f"Abertura inválida: {ap}",
                )
            )
        if y < 0 or y > 100 or not math.isfinite(y):
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="PASSING_OUT_OF_RANGE",
                    location=location,
                    message=f"% passante fora da faixa [0, 100]: {y}",
                )
            )
    pairs = sorted(zip(apertures_um, passing_pct, strict=True), reverse=True)
    for (d1, y1), (d2, y2) in itertools.pairwise(pairs):
        if y2 > y1 + 1e-6:
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="NON_MONOTONIC_PASSING",
                    location=location,
                    message=(
                        f"% passante cresce ao reduzir a abertura "
                        f"({d1:g} µm: {y1:.2f}% → {d2:g} µm: {y2:.2f}%)."
                    ),
                )
            )
    return issues


def import_psd_dataset(
    data: bytes,
    filename: str,
    *,
    size_col: int,
    value_col: int,
    first_data_row: int,
    size_unit: SizeUnit,
    distribution_kind: DistributionKind,
    total_solids_tph: float | None = None,
    water_tph: float = 0.0,
    target_apertures_um: list[float] | None = None,
    sheet: str | None = None,
    last_data_row: int | None = None,
) -> ImportedPsdDataset:
    """Extrai, valida, converte unidades e rastreia uma curva granulométrica de arquivo tabular."""
    if water_tph < 0 or not math.isfinite(water_tph):
        raise ValueError("water_tph deve ser finito e >= 0")

    _, _, chosen, rows = _load_tabular(data, filename, sheet)
    issues = _scan_prompt_injection(rows, chosen)
    provenance: list[CellProvenance] = []

    raw_sizes_um: list[float] = []
    raw_vals: list[float] = []
    pan_value = 0.0
    end_row = last_data_row or len(rows)

    for r_idx in range(first_data_row, min(end_row, len(rows)) + 1):
        row = rows[r_idx - 1]
        s_cell = row[size_col - 1] if size_col - 1 < len(row) else None
        v_cell = row[value_col - 1] if value_col - 1 < len(row) else None

        # Ignora linhas completamente em branco ou subtotais textuais
        if s_cell in (None, "") and v_cell in (None, ""):
            continue
        if isinstance(s_cell, str) and _norm(s_cell) in {"total", "soma", "media"}:
            continue
        if isinstance(s_cell, str) and _norm(s_cell) in {"fundo", "pan", "passante"}:
            if distribution_kind in {"retained_pct", "solids_tph", "solids_kgh", "solids_tpd"}:
                try:
                    pan_num = parse_number(v_cell)
                except ValueError:
                    continue
                if pan_num < 0:
                    issues.append(
                        ValidationIssue(
                            severity="error",
                            code="NEGATIVE_VALUE",
                            location=_cell_ref(chosen, r_idx, value_col),
                            message=f"Valor negativo fisicamente impossível ({pan_num}) no fundo.",
                        )
                    )
                else:
                    pan_value += pan_num
            continue
        try:
            s_num = parse_number(s_cell)
            v_num = parse_number(v_cell)
        except ValueError as err:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    code="SKIPPED_NON_NUMERIC_ROW",
                    location=_cell_ref(chosen, r_idx, size_col),
                    message=f"Linha {r_idx} ignorada por valor não numérico ({err}).",
                )
            )
            continue
        if s_num <= 0:
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="NON_POSITIVE_APERTURE",
                    location=_cell_ref(chosen, r_idx, size_col),
                    message=f"Abertura não positiva ({s_num}) na linha {r_idx}.",
                )
            )
            continue
        if v_num < 0:
            issues.append(
                ValidationIssue(
                    severity="error",
                    code="NEGATIVE_VALUE",
                    location=_cell_ref(chosen, r_idx, value_col),
                    message=f"Valor negativo fisicamente impossível ({v_num}) na linha {r_idx}.",
                )
            )
            continue

        s_um = _size_to_um(s_num, size_unit)
        raw_sizes_um.append(s_um)
        raw_vals.append(v_num)
        provenance.append(
            CellProvenance(
                source_file=filename,
                sheet=chosen,
                cell=_cell_ref(chosen, r_idx, value_col),
                original_value=str(v_cell),
                original_unit=distribution_kind,
                converted_value=v_num,
                converted_unit="t/h" if distribution_kind.startswith("solids_") else "%",
                method="deterministic_parse_number",
                confidence=1.0,
                data_class="medida",
                validation_status="valid",
            )
        )

    if len(raw_sizes_um) < 2:
        raise ValueError("Menos de 2 linhas numéricas válidas encontradas para granulometria")

    # Ordena decrescente por abertura
    paired = sorted(zip(raw_sizes_um, raw_vals, strict=True), reverse=True)
    apertures_um = [p[0] for p in paired]
    vals = [p[1] for p in paired]

    # Converte para passante acumulada (%) e determina total_solids_tph
    if distribution_kind == "cumulative_passing_pct":
        passing_pct = vals
        if total_solids_tph is None or total_solids_tph <= 0:
            raise ValueError("Informe total_solids_tph > 0 para curvas em % passante acumulado")
        resolved_total = float(total_solids_tph)
    elif distribution_kind == "cumulative_retained_pct":
        passing_pct = [100.0 - v for v in vals]
        if total_solids_tph is None or total_solids_tph <= 0:
            raise ValueError("Informe total_solids_tph > 0 para curvas em % retido acumulado")
        resolved_total = float(total_solids_tph)
    elif distribution_kind == "retained_pct":
        total_pct = sum(vals) + pan_value
        if abs(total_pct - 100.0) > 1.0:
            issues.append(
                ValidationIssue(
                    severity="warning",
                    code="RETAINED_SUM_NOT_100",
                    location=f"{chosen}!{get_column_letter(value_col)}",
                    message=f"Soma de % retido simples = {total_pct:.2f}% (diferente de 100%).",
                )
            )
        cum = 0.0
        passing_pct = []
        for v in vals:
            cum += v
            passing_pct.append(
                max(0.0, 100.0 - (100.0 * cum / total_pct if total_pct > 0 else 0.0))
            )
        if total_solids_tph is None or total_solids_tph <= 0:
            raise ValueError("Informe total_solids_tph > 0 para curvas em % retido simples")
        resolved_total = float(total_solids_tph)
    else:
        scale = 1.0
        if distribution_kind == "solids_kgh":
            scale = 1e-3
        elif distribution_kind == "solids_tpd":
            scale = 1.0 / 24.0
        tph_vals = [v * scale for v in vals]
        pan_tph = pan_value * scale
        resolved_total = float(sum(tph_vals) + pan_tph)
        if resolved_total <= 0:
            raise ValueError("Vazão total de sólidos deve ser maior que zero")
        cum_m = 0.0
        passing_pct = []
        for m in tph_vals:
            cum_m += m
            passing_pct.append(max(0.0, 100.0 * (1.0 - cum_m / resolved_total)))

    issues.extend(validate_psd_values(apertures_um, passing_pct, location=chosen))
    errors = [i for i in issues if i.severity == "error"]
    if errors:
        detail = "; ".join(f"[{e.code}] {e.message}" for e in errors)
        raise ValueError(f"Dados granulométricos inválidos: {detail}")

    tgt_apertures = list(target_apertures_um) if target_apertures_um else list(apertures_um)
    grid = SizeGrid(tuple(tgt_apertures))
    solids_by_class, regrid_issues = regrid_passing_to_classes(
        apertures_um, passing_pct, tgt_apertures, resolved_total
    )
    issues.extend(regrid_issues)

    p80 = grid.size_at_passing(np.array(solids_by_class, dtype=np.float64), 0.8)
    solids_pct = (
        100.0 * resolved_total / (resolved_total + water_tph)
        if (resolved_total + water_tph) > 0
        else None
    )

    return ImportedPsdDataset(
        source_file=filename,
        sheet=chosen,
        distribution_kind=distribution_kind,
        size_unit=size_unit,
        source_apertures_um=apertures_um,
        source_passing_percent=passing_pct,
        target_apertures_um=tgt_apertures,
        solids_by_class_tph=solids_by_class,
        total_solids_tph=resolved_total,
        water_tph=water_tph,
        solids_percent=solids_pct,
        p80_um=p80,
        provenance=provenance,
        issues=issues,
        needs_human_confirmation=True,
    )
