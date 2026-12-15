"""Energia específica de Bond: verificação independente do projeto de moagem."""

from math import isfinite, sqrt

import numpy as np

from coreminer.design.schema import DesignRequest
from coreminer.sizing import SizeGrid


def bond_specific_energy_kwh_t(wi_kwh_t: float, f80_um: float, p80_um: float) -> float:
    """Energia da lei de Bond, W = 10·Wi·(1/√P80 − 1/√F80), em kWh/t (tamanhos em µm).

    Dá apenas a energia; não prevê a distribuição granulométrica do produto.
    Devolve 0,0 quando a alimentação já é mais fina que o alvo (F80 ≤ P80).
    """
    for nome, v in (("Wi", wi_kwh_t), ("F80", f80_um), ("P80", p80_um)):
        if not (isfinite(v) and v > 0):
            raise ValueError(f"{nome} deve ser positivo e finito (recebido {v})")
    if f80_um <= p80_um:
        return 0.0
    return 10.0 * wi_kwh_t * (1.0 / sqrt(p80_um) - 1.0 / sqrt(f80_um))


def feed_f80_um(request: DesignRequest) -> float | None:
    """F80 da alimentação somada sobre as espécies; None se não for mensurável."""
    grid = SizeGrid(tuple(request.apertures_um))
    masses = np.asarray(request.feed_solids_tph, dtype=float).sum(axis=1)
    return grid.size_at_passing(masses, 0.8)
