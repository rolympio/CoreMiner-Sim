"""Ponto operacional do circuito de moagem, com o simulador existente no laço."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from scipy.optimize import brentq, differential_evolution

from coreminer.design.circuit import build_grinding_project, dilution_water_tph, grinding_project
from coreminer.design.energy import bond_specific_energy_kwh_t, feed_f80_um
from coreminer.design.schema import DesignRequest, DesignResult
from coreminer.project import PortRef, Project, SimulationResult, simulate
from coreminer.solver.fixed_point import ConvergenceError

# Restrições de viabilidade e faixas de busca. Origem D (hipóteses de engenharia, sem fonte).
MAX_CIRCULATING_LOAD_PERCENT = 400.0
MAX_GLOBAL_RESIDUAL_TPH = 1e-6
CYCLONE_FEED_SOLIDS_PERCENT = (30.0, 60.0)
POWER_RANGE_BOND = (0.3, 3.0)  # múltiplos da potência de Bond, se não houver limite pedido
D50C_RANGE_TARGET = (0.5, 3.0)  # múltiplos do P80 alvo

EXPERIMENTAL = [
    "Moinho Herbst-Fuerstenau: cinética de exemplo (se1, ζ1, ζ2, β, γ, φ5), origem D, "
    "não calibrada para este minério.",
    "Ciclone de partição: nitidez 2 e 20% da água ao underflow, origem D.",
    f"Carga circulante máxima {MAX_CIRCULATING_LOAD_PERCENT:.0f}% e sólidos na alimentação "
    f"do ciclone entre {CYCLONE_FEED_SOLIDS_PERCENT[0]:.0f}% e "
    f"{CYCLONE_FEED_SOLIDS_PERCENT[1]:.0f}%: limites de projeto, origem D.",
]


def cap_notes(circulating_load_percent: float) -> list[str]:
    """Aviso quando o limite de carga circulante (origem D) é a restrição ativa."""
    if circulating_load_percent < 0.95 * MAX_CIRCULATING_LOAD_PERCENT:
        return []
    return [
        f"Restrição ativa: carga circulante {circulating_load_percent:.0f}% no limite de "
        f"{MAX_CIRCULATING_LOAD_PERCENT:.0f}% (hipótese, origem D). A energia específica "
        "depende desse limite."
    ]


@dataclass(frozen=True)
class _Point:
    power_kw: float
    d50c_um: float
    solids_percent: float
    p80_um: float
    circulating_load_percent: float


def _stream_tph(result: SimulationResult, unit: str, port: str) -> tuple[float, float | None]:
    ref = PortRef(unit=unit, port=port)
    stream = next(s for s in result.streams if s.source == ref)
    return stream.solids_tph, stream.p80_um


def _check(
    request: DesignRequest, project: Project, power: float, d50: float, pct: float
) -> _Point | None:
    """Simula; None se não convergir ou violar residual, carga circulante ou diluição."""
    try:
        result = simulate(project)
    except (ConvergenceError, ValueError):  # UnitError é ValueError
        return None
    _, p80 = _stream_tph(result, "ciclone", "overflow")
    under, _ = _stream_tph(result, "ciclone", "underflow")
    cyclone_feed, _ = _stream_tph(result, "caixa", "product")
    load = 100 * under / sum(map(sum, request.feed_solids_tph))
    if (
        p80 is None
        or result.global_residual_tph > MAX_GLOBAL_RESIDUAL_TPH
        or load > MAX_CIRCULATING_LOAD_PERCENT
        or dilution_water_tph(request, cyclone_feed, pct) < 0
    ):
        return None
    return _Point(power, d50, pct, p80, load)


def _evaluate(request: DesignRequest, power: float, d50: float, pct: float) -> _Point | None:
    # Sem diluição: o balanço de sólidos (P80, carga) não depende da água neste circuito.
    return _check(request, grinding_project(request, power, d50, 0.0), power, d50, pct)


def _in_tolerance(request: DesignRequest, p80_um: float) -> bool:
    return abs(p80_um / request.target_p80_um - 1) <= request.p80_tolerance


def _refine(request: DesignRequest, best: _Point, bounds: tuple[float, float]) -> _Point | None:
    """Potência que leva o P80 exatamente ao alvo no corte e na diluição do melhor ponto.

    Com corte fixo o P80 cai monotonicamente com a potência, então o mínimo está sobre a
    restrição; brentq evita as diferenças finitas ruidosas de um SLSQP sobre o solver iterativo.
    """

    def error(power: float) -> float:
        point = _evaluate(request, power, best.d50c_um, best.solids_percent)
        if point is None:
            raise ValueError("ponto inviável no refino")
        return point.p80_um - request.target_p80_um

    lo, hi = max(bounds[0], 0.85 * best.power_kw), min(bounds[1], 1.15 * best.power_kw)
    try:
        power = float(brentq(error, lo, hi, xtol=1e-3))
    except ValueError:  # sem troca de sinal ou ponto inviável no intervalo
        return None
    return _evaluate(request, power, best.d50c_um, best.solids_percent)


def design_grinding(request: DesignRequest, *, popsize: int = 8, maxiter: int = 25) -> DesignResult:
    """Menor energia específica com P80 do overflow no alvo (restrição dura).

    `popsize` e `maxiter` vão para differential_evolution; os testes usam valores menores
    para rodar rápido.
    """
    f80 = feed_f80_um(request)
    if f80 is None:
        return DesignResult(
            status="infeasible",
            diagnosis=["F80 da alimentação não mensurável na malha de peneiras informada."],
        )
    bond = bond_specific_energy_kwh_t(request.bond_wi_kwh_t.value, f80, request.target_p80_um)
    if f80 <= request.target_p80_um:
        return DesignResult(
            status="no_grinding_needed", specific_energy_kwh_t=0.0, bond_check_kwh_t=bond
        )

    fresh_tph = sum(map(sum, request.feed_solids_tph))
    bond_kw = bond * fresh_tph
    hi = request.max_mill_power_kw or POWER_RANGE_BOND[1] * bond_kw
    power_bounds = (min(POWER_RANGE_BOND[0] * bond_kw, 0.5 * hi), hi)
    target = request.target_p80_um
    bounds = [
        power_bounds,
        (D50C_RANGE_TARGET[0] * target, D50C_RANGE_TARGET[1] * target),
        CYCLONE_FEED_SOLIDS_PERCENT,
    ]
    feasible: list[_Point] = []
    worst = hi / fresh_tph  # qualquer ponto fora da tolerância custa mais que um dentro

    def objective(x: NDArray[np.float64], /) -> float:
        point = _evaluate(request, *map(float, x))
        if point is None:
            return 10 * worst + 1e3
        error = abs(point.p80_um / target - 1)
        if error <= request.p80_tolerance:
            feasible.append(point)
            return point.power_kw / fresh_tph
        return worst + 1e3 * error  # penalidade só guia a busca; nunca vira solução

    differential_evolution(
        objective, bounds, seed=request.seed, polish=False, popsize=popsize, maxiter=maxiter
    )
    candidates = sorted(feasible, key=lambda p: p.power_kw)[:1]
    if candidates and (refined := _refine(request, candidates[0], power_bounds)):
        candidates.insert(0, refined)
    for point in candidates:
        if not _in_tolerance(request, point.p80_um):
            continue
        try:
            project = build_grinding_project(
                request, point.power_kw, point.d50c_um, point.solids_percent
            )
        except (ConvergenceError, ValueError):
            continue
        final = _check(request, project, point.power_kw, point.d50c_um, point.solids_percent)
        if final is None or not _in_tolerance(request, final.p80_um):
            continue
        return DesignResult(
            status="ok",
            project=project,
            achieved_p80_um=final.p80_um,
            circulating_load_percent=final.circulating_load_percent,
            specific_energy_kwh_t=final.power_kw / fresh_tph,
            bond_check_kwh_t=bond,
            experimental=EXPERIMENTAL + cap_notes(final.circulating_load_percent),
        )
    return DesignResult(
        status="infeasible",
        bond_check_kwh_t=bond,
        experimental=EXPERIMENTAL,
        diagnosis=[
            f"Nenhum ponto atingiu P80 {target:g} µm ± {100 * request.p80_tolerance:g}% com "
            f"potência até {hi:.0f} kW, carga circulante até "
            f"{MAX_CIRCULATING_LOAD_PERCENT:.0f}% e simulação convergida."
        ],
    )
