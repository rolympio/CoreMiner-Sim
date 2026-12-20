"""Análises de sensibilidade e comparação de cenários sobre o solver oficial.

Nenhum cálculo físico é duplicado aqui: todo ponto chama `coreminer.project.simulate`.
"""

from __future__ import annotations

from collections.abc import Sequence

from pydantic import BaseModel, ConfigDict, Field

from coreminer.project import Project, SimulationResult, UnitSpec, simulate


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class SensitivityPoint(_Model):
    """Resultado de uma execução da varredura paramétrica."""

    value: float
    status: str  # "ok" ou "error"
    error: str | None = None
    iterations: int | None = None
    global_residual_tph: float | None = None
    product_solids_tph: dict[str, float] = Field(default_factory=dict)
    product_p80_um: dict[str, float | None] = Field(default_factory=dict)
    product_fe_percent: dict[str, float | None] = Field(default_factory=dict)
    product_fe_recovery_percent: dict[str, float | None] = Field(default_factory=dict)
    unit_indicators: dict[str, float] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)


class SensitivityResult(_Model):
    """Resumo estruturado de uma varredura 1D de parâmetro."""

    unit_id: str
    parameter: str
    points: list[SensitivityPoint]
    validation_notice: str = (
        "Resultados gerados pelo solver oficial; modelos não validados com dados industriais reais."
    )


def _with_param(project: Project, unit_id: str, parameter: str, value: float) -> Project:
    found = False
    units: list[UnitSpec] = []
    for unit in project.units:
        if unit.id == unit_id:
            found = True
            params = {**unit.params, parameter: value}
            units.append(unit.model_copy(update={"params": params}))
        else:
            units.append(unit)
    if not found:
        raise ValueError(f"Equipamento não encontrado no projeto: {unit_id!r}")
    return project.model_copy(update={"units": units})


def _extract_point(value: float, unit_id: str, result: SimulationResult) -> SensitivityPoint:
    products = [s for s in result.streams if s.is_product]

    def _port_key(unit: str, port: str) -> str:
        return f"{unit}.{port}"

    return SensitivityPoint(
        value=value,
        status="ok",
        iterations=result.iterations,
        global_residual_tph=result.global_residual_tph,
        product_solids_tph={
            _port_key(s.source.unit, s.source.port): s.solids_tph for s in products
        },
        product_p80_um={_port_key(s.source.unit, s.source.port): s.p80_um for s in products},
        product_fe_percent={
            _port_key(s.source.unit, s.source.port): s.fe_percent for s in products
        },
        product_fe_recovery_percent={
            _port_key(s.source.unit, s.source.port): s.fe_recovery_percent for s in products
        },
        unit_indicators=dict(result.unit_indicators.get(unit_id, {})),
        warnings=list(result.warnings),
    )


def run_sensitivity(
    project: Project,
    unit_id: str,
    parameter: str,
    values: Sequence[float],
) -> SensitivityResult:
    """Executa varredura determinística de 1 parâmetro usando exclusivamente `simulate()`."""
    if not values:
        raise ValueError("Informe ao menos um valor para a análise de sensibilidade")
    if len(values) > 200:
        raise ValueError("Limite de 200 pontos por análise de sensibilidade")

    # Valida existência do equipamento antes de iniciar a varredura.
    if not any(u.id == unit_id for u in project.units):
        raise ValueError(f"Equipamento não encontrado no projeto: {unit_id!r}")

    points: list[SensitivityPoint] = []
    for raw in values:
        val = float(raw)
        candidate = _with_param(project, unit_id, parameter, val)
        try:
            sim = simulate(candidate)
        except Exception as exc:
            points.append(SensitivityPoint(value=val, status="error", error=str(exc)))
        else:
            points.append(_extract_point(val, unit_id, sim))
    return SensitivityResult(unit_id=unit_id, parameter=parameter, points=points)
