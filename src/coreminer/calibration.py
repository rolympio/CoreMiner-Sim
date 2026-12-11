"""Ajuste dos fatores F1-F4 de Plitt a campanhas de amostragem.

Mínimos quadrados sem pesos: os dados devem chegar com o balanço já reconciliado.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from scipy.optimize import least_squares

from coreminer.equipments.cyclones import PlittCyclone, PlittCycloneParams
from coreminer.equipments.plant import CycloneBattery
from coreminer.project import Project, build_units, solve
from coreminer.solver.circuit import Port, UnitError
from coreminer.stream import Stream

_BASE_FACTORS = ("d50_factor", "split_factor", "sharpness_factor")
_ALL_FACTORS = (*_BASE_FACTORS, "pressure_factor")


@dataclass(frozen=True)
class CycloneObservation:
    feed: Stream
    underflow_size_fractions: tuple[float, ...]  # fração mássica seca por classe
    water_to_underflow: float
    pressure_kpa: float | None = None


def _single_params(params: PlittCycloneParams) -> PlittCycloneParams:
    """Extrai apenas os campos de PlittCycloneParams (descarta units_in_parallel)."""
    return PlittCycloneParams(
        **{name: getattr(params, name) for name in PlittCycloneParams.model_fields}
    )


def fit_plitt_factors(
    initial: PlittCycloneParams, observations: Sequence[CycloneObservation]
) -> PlittCycloneParams:
    if not observations or any(
        len(o.underflow_size_fractions) != o.feed.grid.n_classes
        or o.feed.water_tph <= 0
        or (o.pressure_kpa is not None and o.pressure_kpa <= 0)
        for o in observations
    ):
        raise ValueError("Campanha vazia, malha incompatível, alimentação sem água ou pressão <= 0")

    fit_pressure = any(o.pressure_kpa is not None for o in observations)
    factor_names = _ALL_FACTORS if fit_pressure else _BASE_FACTORS
    base = _single_params(initial)

    def single_params(log_factors: NDArray[np.float64]) -> PlittCycloneParams:
        factors = dict(zip(factor_names, np.exp(log_factors).tolist(), strict=True))
        return base.model_copy(update=factors)

    def residuals(log_factors: NDArray[np.float64]) -> NDArray[np.float64]:
        cyclone = PlittCyclone(single_params(log_factors))
        errors: list[float] = []
        for o in observations:
            under = cyclone.calculate({"feed": o.feed})["underflow"]
            fractions = (
                under.solids_by_size_tph / under.solids_total_tph
                if under.solids_total_tph > 0
                else np.zeros(o.feed.grid.n_classes)
            )
            errors.extend(fractions - o.underflow_size_fractions)
            errors.append(under.water_tph / o.feed.water_tph - o.water_to_underflow)
            if o.pressure_kpa is not None:
                predicted_kpa = cyclone.performance(o.feed).pressure_kpa
                errors.append((predicted_kpa - o.pressure_kpa) / o.pressure_kpa)
        return np.array(errors)

    start = np.log([getattr(initial, name) for name in factor_names])
    limit = np.log(20)
    solution = least_squares(residuals, np.clip(start, -limit, limit), bounds=(-limit, limit))
    if not solution.success:
        raise RuntimeError(f"Calibração não convergiu: {solution.message}")
    updates = dict(zip(factor_names, np.exp(solution.x).tolist(), strict=True))
    return initial.model_copy(update=updates)


@dataclass(frozen=True)
class ProjectCalibration:
    params: PlittCycloneParams
    rms_before_percent: float  # desvio da passante do underflow, em pontos percentuais
    rms_after_percent: float
    warning: str = ""


def calibrate_cyclone(
    project: Project,
    unit: str,
    water_to_underflow: float,
    pressure_kpa: float | None = None,
) -> ProjectCalibration:
    """Ajusta F1-F3 (e F4 se pressure_kpa for informada) usando a alimentação calculada.

    Aceita hidrociclone Plitt individual ou bateria de hidrociclones (Plitt).
    Em circuito fechado a alimentação muda após o ajuste: simule e compare de novo.
    """
    cyclone = build_units(project).get(unit)
    if not isinstance(cyclone, PlittCyclone | CycloneBattery):
        raise UnitError(
            unit, "a calibração vale apenas para o hidrociclone Plitt ou bateria de ciclones Plitt"
        )
    measured = next(
        (
            m.passing_percent
            for m in project.measurements
            if m.source.unit == unit and m.source.port == "underflow"
        ),
        None,
    )
    grid, feeds, result = solve(project)
    if measured is None or len(measured) != len(grid.apertures_um):
        raise UnitError(unit, "informe a passante medida no underflow, um valor por abertura")
    classes = -np.diff([100.0, *measured, 0.0])
    if np.any(classes < 0):
        raise UnitError(unit, "a passante medida deve diminuir junto com a abertura")
    source = next((c.source for c in project.connections if c.target.unit == unit), None)
    port = Port(unit, "feed")
    feed = result.streams[Port(source.unit, source.port)] if source else feeds[port]
    if isinstance(cyclone, CycloneBattery):
        n = cyclone.params.units_in_parallel
        single_feed = Stream(feed.grid, feed.species, feed.solids_tph / n, feed.water_tph / n)
    else:
        single_feed = feed

    observation = CycloneObservation(
        single_feed, tuple(classes / 100), water_to_underflow, pressure_kpa
    )
    fitted = fit_plitt_factors(cyclone.params, [observation])

    def rms(params: PlittCycloneParams) -> float:
        under = PlittCyclone(_single_params(params)).calculate({"feed": single_feed})["underflow"]
        passing = 100 * grid.cumulative_passing(under.solids_by_size_tph)
        return float(np.sqrt(np.mean((passing - measured) ** 2)))

    before, after = rms(cyclone.params), rms(fitted)
    if after > before + 1e-6:
        raise UnitError(
            unit,
            f"calibração recusada: o desvio piorou ({before:.2f} → {after:.2f} pontos %). "
            "Confira a passante e a fração de água medidas",
        )
    checked = _ALL_FACTORS if pressure_kpa is not None else _BASE_FACTORS
    # Faixa indicativa, sugerida pela auditoria; não vem de fonte publicada.
    odd = [
        f"F{i} = {value:.2f}"
        for i, name in enumerate(checked, start=1)
        if not 0.2 <= (value := getattr(fitted, name)) <= 5
    ]
    warning = (
        f"Fatores pouco plausíveis ({', '.join(odd)}): não use sem conferir os dados."
        if odd
        else ""
    )
    return ProjectCalibration(fitted, before, after, warning)
