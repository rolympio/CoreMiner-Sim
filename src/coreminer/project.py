"""Arquivo de projeto (JSON) e a simulação a partir dele."""

from typing import Annotated, Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from coreminer.equipment import Equipment, load_equipment_types
from coreminer.sizing import SizeGrid
from coreminer.solver.circuit import (
    CircuitResult,
    Connection,
    Port,
    Residual,
    UnitError,
    solve_circuit,
)
from coreminer.stream import Species, Stream

SUPPORTED_FORMAT_VERSION = 1


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class PortRef(_Model):
    unit: str
    port: str


class SpeciesSpec(_Model):
    id: str = Field(min_length=1)
    density_t_m3: float = Field(gt=0)
    # Teores em massa, só para os relatórios; não afetam o cálculo.
    fe_percent: float | None = Field(default=None, ge=0, le=100)
    sio2_percent: float | None = Field(default=None, ge=0, le=100)


class Position(_Model):
    x: float = 0
    y: float = 0


class Appearance(_Model):
    """Aparência do bloco no desenho; não afeta o cálculo."""

    icon: str = Field(default="", max_length=40)
    color: str = Field(default="", pattern=r"^(#[0-9a-fA-F]{6})?$")
    flipped: bool = False


class UnitSpec(_Model):
    id: str = Field(min_length=1)
    type: str
    params: dict[str, Any] = {}
    position: Position = Position()
    appearance: Appearance = Appearance()
    # Identifica a versão do modelo (e hash, se modelo do usuário) com que o projeto foi salvo.
    model_version: str | None = Field(default=None, max_length=20)
    model_sha256: str | None = Field(default=None, max_length=64)


class ConnectionSpec(_Model):
    source: PortRef
    target: PortRef


class FeedSpec(_Model):
    target: PortRef
    solids_tph: list[list[float]]  # [classe][espécie]
    water_tph: float = Field(ge=0)


class Measurement(_Model):
    """Granulometria medida de uma saída: passante (%) em cada abertura. Não afeta o cálculo."""

    source: PortRef
    passing_percent: list[Annotated[float, Field(ge=0, le=100)]] = Field(max_length=100)


class Project(_Model):
    format_version: Literal[1] = 1
    name: str = "Projeto sem nome"
    apertures_um: list[float] = Field(max_length=100)
    species: list[SpeciesSpec] = Field(min_length=1, max_length=50)
    units: list[UnitSpec] = Field(max_length=500)
    connections: list[ConnectionSpec] = Field(max_length=2000)
    feeds: list[FeedSpec] = Field(max_length=500)
    measurements: list[Measurement] = Field(default=[], max_length=500)


class StreamResult(BaseModel):
    source: PortRef
    is_product: bool
    solids_tph: float
    water_tph: float
    solids_percent: float | None
    pulp_density_t_m3: float | None
    p80_um: float | None
    passing_percent: list[float] | None  # em cada abertura
    solids_by_species_tph: list[float]
    fe_percent: float | None = None
    sio2_percent: float | None = None
    fe_recovery_percent: float | None = None  # em relação ao Fe alimentado


class SimulationResult(BaseModel):
    streams: list[StreamResult]
    feeds: list[StreamResult]
    iterations: int
    residual_history: list[float]
    global_residual_tph: float
    unit_residual_tph: dict[str, float]
    warnings: list[str] = []
    unit_indicators: dict[str, dict[str, float]] = {}
    example_units: list[str] = []  # com todos os parâmetros ainda iguais aos de exemplo


def build_units(project: Project) -> dict[str, Equipment[Any]]:
    types = load_equipment_types()
    units: dict[str, Equipment[Any]] = {}
    for spec in project.units:
        if spec.id in units:
            raise UnitError(spec.id, "identificador duplicado")
        if spec.type not in types:
            hint = (
                " (falta o arquivo na pasta modelos, ou ele tem erro)"
                if spec.type.startswith("usuario.")
                else ""
            )
            raise UnitError(spec.id, f"tipo de equipamento não instalado: {spec.type}{hint}")
        cls = types[spec.type]
        try:
            units[spec.id] = cls(cls.Params.model_validate(spec.params))
        except ValidationError as error:
            details = "; ".join(
                f"{'.'.join(map(str, e['loc'])) or 'parâmetros'}: {e['msg']}"
                for e in error.errors()
            )
            raise UnitError(spec.id, details) from error
    return units


def _summary(grid: SizeGrid, source: PortRef, stream: Stream, is_product: bool) -> StreamResult:
    by_size = stream.solids_by_size_tph
    has_solids = stream.solids_total_tph > 0
    fraction = stream.solids_mass_fraction
    return StreamResult(
        source=source,
        is_product=is_product,
        solids_tph=stream.solids_total_tph,
        water_tph=stream.water_tph,
        solids_percent=None if fraction is None else 100 * fraction,
        pulp_density_t_m3=stream.pulp_density_t_m3,
        p80_um=grid.size_at_passing(by_size, 0.8) if has_solids else None,
        passing_percent=(100 * grid.cumulative_passing(by_size)).tolist() if has_solids else None,
        solids_by_species_tph=stream.solids_by_species_tph.tolist(),
    )


def _solve_with_units(
    project: Project,
) -> tuple[SizeGrid, dict[Port, Stream], dict[str, Equipment[Any]], CircuitResult]:
    grid = SizeGrid(tuple(project.apertures_um))
    species = tuple(Species(s.id, s.density_t_m3) for s in project.species)
    feeds: dict[Port, Stream] = {}
    for feed in project.feeds:
        port = Port(feed.target.unit, feed.target.port)
        if port in feeds:
            raise UnitError(port.unit, f"duas alimentações na porta {port.port}")
        try:
            feeds[port] = Stream(grid, species, np.array(feed.solids_tph), feed.water_tph)
        except ValueError as error:
            raise UnitError(port.unit, f"alimentação: {error}") from error
    connections = [
        Connection(Port(c.source.unit, c.source.port), Port(c.target.unit, c.target.port))
        for c in project.connections
    ]
    units = build_units(project)
    return grid, feeds, units, solve_circuit(units, connections, feeds)


def solve(project: Project) -> tuple[SizeGrid, dict[Port, Stream], CircuitResult]:
    grid, feeds, _, result = _solve_with_units(project)
    return grid, feeds, result


def _add_grades(project: Project, streams: list[StreamResult], feeds: list[StreamResult]) -> None:
    """Teor de cada corrente; só quando todas as espécies informam o elemento."""
    for field in ("fe_percent", "sio2_percent"):
        grades = [getattr(s, field) for s in project.species]
        if any(g is None for g in grades):
            continue
        for stream in (*streams, *feeds):
            if stream.solids_tph > 0:
                metal = float(np.dot(stream.solids_by_species_tph, grades))
                setattr(stream, field, metal / stream.solids_tph)
    head = sum(f.solids_tph * f.fe_percent for f in feeds if f.fe_percent is not None)
    for stream in streams:
        if head > 0 and stream.fe_percent is not None:
            stream.fe_recovery_percent = 100 * stream.solids_tph * stream.fe_percent / head


_COMMINUTION = ("comminution.", "grinding.ball", "grinding.vertical")
_CLASSIFICATION = ("classification.", "grinding.partition", "grinding.plitt")


def _inert(project: Project, result: CircuitResult) -> list[str]:
    """Equipamento que, na prática, não fez nada: o balanço fecha e engana."""
    found = []
    for spec in project.units:
        inputs = result.unit_inputs[spec.id]
        feed = inputs.get("feed")
        if feed is None or feed.solids_total_tph == 0:
            continue
        outputs = [s for port, s in result.streams.items() if port.unit == spec.id]
        total = feed.solids_total_tph
        if spec.type.startswith(_COMMINUTION):
            moved = np.abs(outputs[0].solids_by_size_tph - feed.solids_by_size_tph).sum()
            if moved < 0.01 * total:
                found.append(
                    f"{spec.id}: não alterou a granulometria. Confira os parâmetros em relação "
                    "às peneiras e à alimentação"
                )
        elif spec.type.startswith(_CLASSIFICATION):
            by_size = feed.solids_by_size_tph
            share = outputs[0].solids_by_size_tph[by_size > 0] / by_size[by_size > 0]
            # Todas as faixas divididas na mesma proporção: só houve divisão de água.
            if share.size > 1 and np.ptp(share) < 0.01:
                found.append(
                    f"{spec.id}: não separou por tamanho. Confira o tamanho de corte em relação "
                    "às peneiras"
                )
    return found


def simulate(project: Project) -> SimulationResult:
    from coreminer.example import unchanged_example_units

    grid, feeds, units, result = _solve_with_units(project)

    def ref(port: Port) -> PortRef:
        return PortRef(unit=port.unit, port=port.port)

    def worst(residual: Residual) -> float:
        return residual.max_abs

    streams = [
        _summary(grid, ref(port), stream, port in result.products)
        for port, stream in result.streams.items()
    ]
    fed = [_summary(grid, ref(port), stream, False) for port, stream in feeds.items()]
    _add_grades(project, streams, fed)
    indicators = {
        uid: shown
        for uid, inputs in result.unit_inputs.items()
        if (shown := units[uid].indicators(inputs))
    }
    warnings = [
        f"{uid}: {message}"
        for uid, inputs in result.unit_inputs.items()
        for message in units[uid].warnings(inputs)
    ]
    warnings += _inert(project, result)
    warnings += [
        f"{spec.id}: versão do modelo mudou desde que este projeto foi salvo "
        f"(salvo v{spec.model_version}, instalado v{units[spec.id].version})"
        for spec in project.units
        if spec.model_version and spec.model_version != units[spec.id].version
    ]
    warnings += [
        f"{spec.id}: o arquivo do modelo mudou desde que este projeto foi salvo"
        for spec in project.units
        if spec.model_sha256 and spec.model_sha256 != getattr(units[spec.id], "sha256", "")
    ]
    return SimulationResult(
        warnings=warnings,
        streams=streams,
        feeds=fed,
        unit_indicators=indicators,
        example_units=unchanged_example_units(project),
        iterations=result.convergence.iterations if result.convergence else 0,
        residual_history=list(result.convergence.residual_history) if result.convergence else [],
        global_residual_tph=worst(result.global_residual),
        unit_residual_tph={uid: worst(r) for uid, r in result.unit_residuals.items()},
    )
