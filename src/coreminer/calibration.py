"""Ajuste dos fatores F1-F3 de Plitt a campanhas de amostragem.

Mínimos quadrados sem pesos: os dados devem chegar com o balanço já reconciliado.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from scipy.optimize import least_squares

from coreminer.equipments.cyclones import PlittCyclone, PlittCycloneParams
from coreminer.stream import Stream

_FACTORS = ("d50_factor", "split_factor", "sharpness_factor")


@dataclass(frozen=True)
class CycloneObservation:
    feed: Stream
    underflow_size_fractions: tuple[float, ...]  # fração mássica seca por classe
    water_to_underflow: float


def fit_plitt_factors(
    initial: PlittCycloneParams, observations: Sequence[CycloneObservation]
) -> PlittCycloneParams:
    if not observations or any(
        len(o.underflow_size_fractions) != o.feed.grid.n_classes or o.feed.water_tph <= 0
        for o in observations
    ):
        raise ValueError("Campanha vazia, malha incompatível ou alimentação sem água")

    def params(log_factors: NDArray[np.float64]) -> PlittCycloneParams:
        factors = dict(zip(_FACTORS, np.exp(log_factors).tolist(), strict=True))
        return initial.model_copy(update=factors)

    def residuals(log_factors: NDArray[np.float64]) -> NDArray[np.float64]:
        cyclone = PlittCyclone(params(log_factors))
        errors: list[float] = []
        for o in observations:
            under = cyclone.calculate({"feed": o.feed})["underflow"]
            fractions = under.solids_by_size_tph / under.solids_total_tph
            errors.extend(fractions - o.underflow_size_fractions)
            errors.append(under.water_tph / o.feed.water_tph - o.water_to_underflow)
        return np.array(errors)

    start = np.log([getattr(initial, name) for name in _FACTORS])
    limit = np.log(20)
    solution = least_squares(residuals, np.clip(start, -limit, limit), bounds=(-limit, limit))
    if not solution.success:
        raise RuntimeError(f"Calibração não convergiu: {solution.message}")
    return params(solution.x)
