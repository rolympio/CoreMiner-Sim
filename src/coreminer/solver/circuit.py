"""Solução sequencial modular de um fluxograma com reciclos."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from graphlib import TopologicalSorter
from typing import Any, NamedTuple

import numpy as np
from numpy.typing import NDArray

from coreminer.equipment import Equipment
from coreminer.solver.fixed_point import ConvergenceError, FixedPointResult, solve_fixed_point
from coreminer.stream import Stream

Vector = NDArray[np.float64]


class UnitError(ValueError):
    """Falha no cálculo de um equipamento específico."""

    def __init__(self, unit: str, message: str) -> None:
        super().__init__(f"{unit}: {message}")
        self.unit = unit


class Port(NamedTuple):
    unit: str
    port: str


class Connection(NamedTuple):
    source: Port
    target: Port


@dataclass(frozen=True)
class Residual:
    """Entradas menos saídas, em t/h."""

    solids_by_species_tph: Vector
    water_tph: float

    @property
    def max_abs(self) -> float:
        return float(max(np.abs(self.solids_by_species_tph).max(), abs(self.water_tph)))


@dataclass(frozen=True)
class CircuitResult:
    streams: dict[Port, Stream]  # toda saída, indexada pela porta de origem
    products: dict[Port, Stream]  # saídas sem conexão
    unit_residuals: dict[str, Residual]
    global_residual: Residual
    tears: tuple[Connection, ...]
    convergence: FixedPointResult | None  # None sem reciclo
    unit_inputs: dict[str, dict[str, Stream]]


def _residual(inputs: Sequence[Stream], outputs: Sequence[Stream]) -> Residual:
    solids = sum(s.solids_by_species_tph for s in inputs) - sum(
        s.solids_by_species_tph for s in outputs
    )
    water = sum(s.water_tph for s in inputs) - sum(s.water_tph for s in outputs)
    return Residual(np.asarray(solids), float(water))


def _validate(
    units: Mapping[str, Equipment[Any]],
    connections: Sequence[Connection],
    feeds: Mapping[Port, Stream],
) -> None:
    for c in connections:
        for end, attribute in ((c.source, "outputs"), (c.target, "inputs")):
            if end.unit not in units or end.port not in getattr(units[end.unit], attribute):
                raise ValueError(f"Conexão aponta para porta inexistente: {end}")
    sources = [c.source for c in connections]
    if len(set(sources)) != len(sources):
        raise ValueError("Uma saída só pode ter uma conexão; use um divisor")
    targets = [c.target for c in connections] + list(feeds)
    expected = {Port(uid, p) for uid, unit in units.items() for p in unit.inputs}
    if len(set(targets)) != len(targets) or set(targets) != expected:
        missing = sorted(f"{p.unit}.{p.port}" for p in expected - set(targets))
        detail = f" Falta em: {', '.join(missing)}." if missing else ""
        raise ValueError(f"Cada entrada precisa de exatamente uma conexão ou alimentação.{detail}")
    bases = {(s.grid, s.species) for s in feeds.values()}
    if len(bases) != 1:
        raise ValueError("Informe alimentações com a mesma malha e as mesmas espécies")


def _tears(units: Sequence[str], connections: Sequence[Connection]) -> tuple[Connection, ...]:
    """Arestas de retorno de uma busca em profundidade."""
    tears: list[Connection] = []
    state: dict[str, bool] = {}  # True enquanto na pilha

    def visit(unit: str) -> None:
        state[unit] = True
        for c in connections:
            if c.source.unit != unit:
                continue
            if state.get(c.target.unit):
                tears.append(c)
            elif c.target.unit not in state:
                visit(c.target.unit)
        state[unit] = False

    for unit in units:
        if unit not in state:
            visit(unit)
    return tuple(tears)


def solve_circuit(
    units: Mapping[str, Equipment[Any]],
    connections: Sequence[Connection],
    feeds: Mapping[Port, Stream],
    *,
    tolerance: float = 1e-11,
    relative_tolerance: float = 1e-9,
    max_iterations: int = 1000,
) -> CircuitResult:
    _validate(units, connections, feeds)
    base = next(iter(feeds.values()))
    shape = base.solids_tph.shape
    size = base.solids_tph.size + 1
    tears = _tears(list(units), connections)
    forward = [c for c in connections if c not in tears]
    order = tuple(
        TopologicalSorter(
            {u: {c.source.unit for c in forward if c.target.unit == u} for u in units}
        ).static_order()
    )
    upstream = {c.target: c.source for c in connections}

    def evaluate(x: Vector) -> tuple[dict[Port, Stream], dict[str, dict[str, Stream]]]:
        streams = {
            c.source: Stream(
                base.grid,
                base.species,
                x[i * size : (i + 1) * size - 1].reshape(shape),
                float(x[(i + 1) * size - 1]),
            )
            for i, c in enumerate(tears)
        }
        used: dict[str, dict[str, Stream]] = {}
        for uid in order:
            unit = units[uid]
            used[uid] = {
                p: feeds[Port(uid, p)] if Port(uid, p) in feeds else streams[upstream[Port(uid, p)]]
                for p in unit.inputs
            }
            try:
                outputs = unit.calculate(used[uid])
            except ValueError as error:
                raise UnitError(uid, str(error)) from error
            for port, stream in outputs.items():
                streams[Port(uid, port)] = stream
        return streams, used

    def mapping(x: Vector) -> Vector:
        streams, _ = evaluate(x)
        return np.concatenate(
            [np.append(streams[c.source].solids_tph, streams[c.source].water_tph) for c in tears]
        )

    x = np.zeros(len(tears) * size)
    convergence = None
    if tears:
        try:
            convergence = solve_fixed_point(
                mapping,
                x,
                tolerance=tolerance,
                relative_tolerance=relative_tolerance,
                max_iterations=max_iterations,
            )
        except ConvergenceError as error:
            loops = ", ".join(f"{c.source.unit} → {c.target.unit}" for c in tears)
            raise ConvergenceError(
                f"O reciclo não convergiu (laço fechado em {loops}). Verifique se todo material "
                "tem por onde sair: divisor devolvendo 100%, ou corte menor que o produto que "
                f"o circuito consegue gerar. Detalhe: {error}"
            ) from error
        x = convergence.values
    streams, used = evaluate(x)

    # Com reciclo, a porta de origem do corte guarda o valor recalculado, não o estimado.
    inflows = {uid: list(inputs.values()) for uid, inputs in used.items()}
    connected = {c.source for c in connections}
    products = {port: s for port, s in streams.items() if port not in connected}
    unit_residuals = {
        uid: _residual(inflows[uid], [streams[Port(uid, p)] for p in units[uid].outputs])
        for uid in order
    }
    global_residual = _residual(list(feeds.values()), list(products.values()))
    # O desbalanço global é a soma dos resíduos dos cortes, proporcional à escala das vazões.
    tear_scale = float(np.max(np.abs(x))) if x.size else 0.0
    allowed = (tolerance + relative_tolerance * tear_scale) * max(1, len(x))
    allowed += 1e-9 * sum(s.solids_total_tph + s.water_tph for s in feeds.values())
    if global_residual.max_abs > allowed:
        worst = max(unit_residuals, key=lambda uid: unit_residuals[uid].max_abs)
        raise UnitError(
            worst,
            f"Balanço global não fecha: {global_residual.max_abs:.3g} t/h "
            "(maior desvio neste equipamento)",
        )
    return CircuitResult(
        streams, products, unit_residuals, global_residual, tears, convergence, used
    )
