"""Teor, recuperação e teto físico de teor de uma corrente de produto."""

from collections.abc import Sequence

import numpy as np

from coreminer.design.concentration_schema import AlternativeMetrics
from coreminer.project import PortRef, Project, SimulationResult, SpeciesSpec


def max_fe_grade_percent(species: Sequence[SpeciesSpec]) -> float:
    """Teor de Fe da espécie mais rica: nenhum produto pode passar disso."""
    return max(s.fe_percent or 0.0 for s in species)


def _grades(project: Project) -> tuple[np.ndarray, np.ndarray]:
    fe = [s.fe_percent for s in project.species]
    sio2 = [s.sio2_percent for s in project.species]
    if any(g is None for g in (*fe, *sio2)):
        raise ValueError("Todas as espécies precisam informar os teores de Fe e SiO2.")
    return np.array(fe, dtype=float), np.array(sio2, dtype=float)


def _fresh_by_species(project: Project) -> np.ndarray:
    return sum(
        (np.asarray(f.solids_tph, dtype=float).sum(axis=0) for f in project.feeds),
        np.zeros(len(project.species)),
    )


def product_metrics(
    project: Project, result: SimulationResult, product: PortRef
) -> AlternativeMetrics:
    """Recuperações em relação à alimentação fresca de todos os `FeedSpec`."""
    stream = next((s for s in result.streams if s.source == product), None)
    if stream is None:
        raise ValueError(f"Saída {product.unit}.{product.port} não encontrada na simulação.")
    fe, sio2 = _grades(project)
    fresh = _fresh_by_species(project)
    if fresh.sum() <= 0:
        raise ValueError("A alimentação fresca não tem sólidos.")
    if fresh @ fe <= 0:
        raise ValueError("A alimentação fresca não tem Fe.")
    out = np.asarray(stream.solids_by_species_tph, dtype=float)
    if out.sum() <= 0:
        raise ValueError(f"A saída {product.unit}.{product.port} não tem sólidos.")
    return AlternativeMetrics(
        fe_grade_percent=float(out @ fe / out.sum()),
        sio2_grade_percent=float(out @ sio2 / out.sum()),
        fe_recovery_percent=float(100 * (out @ fe) / (fresh @ fe)),
        mass_recovery_percent=float(100 * out.sum() / fresh.sum()),
        p80_um=stream.p80_um,
    )


def iron_balance_error_tph(project: Project, result: SimulationResult) -> float:
    """|Fe alimentado − Fe em todos os produtos| em t/h (Fe = teor da espécie × sólidos)."""
    fe, _ = _grades(project)
    fed = float(_fresh_by_species(project) @ fe) / 100
    out = sum(
        (np.asarray(s.solids_by_species_tph, dtype=float) @ fe) / 100
        for s in result.streams
        if s.is_product
    )
    return abs(fed - float(out))
