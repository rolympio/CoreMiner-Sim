"""Avaliação e otimização de um candidato de concentração (CCDS Etapa 2).

Maximiza a recuperação de Fe do produto com a especificação (Fe, SiO2, P80 e recuperação
mínima) como restrição dura. A penalidade só guia a busca: a viabilidade é decidida por
`_check_candidate`, como `_check` na Etapa 1, e o ponto escolhido é reconfirmado por uma
simulação nova do projeto exportado.
"""

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from scipy.optimize import differential_evolution

from coreminer.design.concentration_schema import (
    Alternative,
    AlternativeMetrics,
    ConcentrationRequest,
    RejectedCandidate,
)
from coreminer.design.metrics import iron_balance_error_tph, product_metrics
from coreminer.design.optimize import residual_limit_tph
from coreminer.design.search import run_search
from coreminer.design.topology import (
    Topology,
    build_candidate_project,
    design_variables,
    product_port,
)
from coreminer.design.topology.build import ENTRY_SOLIDS_PERCENT, _overflow_flows
from coreminer.project import PortRef, Project, SimulationResult, simulate
from coreminer.solver.fixed_point import ConvergenceError

# Folga do P80 do produto: p80 <= product_p80_um * (1 + P80_ALLOWANCE). Hipótese, origem D:
# a mesma tolerância padrão da Etapa 1 (ConcentrationRequest não tem campo de tolerância).
P80_ALLOWANCE = 0.02
ACTIVE_BAND = 0.01  # restrição a menos de 1% do limite é "ativa"
SIO2_SCALE_FLOOR = 1.0  # pontos percentuais: normaliza a violação de SiO2 mesmo com limite 0
FAILED = 1e6  # objetivo de um ponto que não simula
PENALTY = 1e3  # objetivo de ponto convergido inviável: PENALTY * (1 + violação normalizada)
GRINDING_OVERFLOW = PortRef(unit="ciclone", port="overflow")
PRIMARY_MILL = "moinho"
# Exceções de um ponto que o tornam inviável (UnitError e LinAlgError são ValueError).
_SOLVER_ERRORS = (ConvergenceError, ValueError, ArithmeticError)


@dataclass(frozen=True)
class _Point:
    values: dict[str, float]
    metrics: AlternativeMetrics | None  # None: não simulou
    violation: float  # soma das violações normalizadas da especificação
    failure: str | None  # None: viável; senão o motivo (código)
    detail: str = ""


def _limit_p80(request: ConcentrationRequest) -> float:
    return request.product_p80_um * (1 + P80_ALLOWANCE)


def _violations(request: ConcentrationRequest, m: AlternativeMetrics) -> dict[str, float]:
    """Violação normalizada de cada restrição dura (0 se atendida)."""
    out = {
        "fe": max(0.0, (request.min_fe_percent - m.fe_grade_percent) / request.min_fe_percent),
        "sio2": max(0.0, m.sio2_grade_percent - request.max_sio2_percent)
        / max(request.max_sio2_percent, SIO2_SCALE_FLOOR),
        # P80 fora da malha (None) conta como violação inteira.
        "p80": 1.0 if m.p80_um is None else max(0.0, m.p80_um / _limit_p80(request) - 1),
    }
    if request.min_fe_recovery_percent:
        target = request.min_fe_recovery_percent
        out["recovery"] = max(0.0, (target - m.fe_recovery_percent) / target)
    return out


def residual_tolerance_tph(request: ConcentrationRequest) -> float:
    """Regra da Etapa 1 sobre a polpa da alimentação nova (sólidos + água do % de sólidos)."""
    solids = sum(map(sum, request.feed_solids_tph))
    return residual_limit_tph(solids * 100 / request.feed_solids_percent)


def _check_candidate(
    request: ConcentrationRequest, project: Project, result: SimulationResult, product: PortRef
) -> tuple[AlternativeMetrics, float, str | None, str]:
    """Métricas, violação, código de falha (None se viável) e detalhe de um ponto simulado.

    Resíduo global de massa e balanço de Fe acima de `residual_tolerance_tph` dão o mesmo
    código, "iron_not_conserved" (o detalhe diz qual dos dois falhou).
    """
    metrics = product_metrics(project, result, product)
    violation = sum(_violations(request, metrics).values())
    tol = residual_tolerance_tph(request)
    # `not (x <= tol)`: NaN também reprova.
    if not (result.global_residual_tph <= tol):
        detail = f"resíduo de massa {result.global_residual_tph:.1e} t/h > {tol:.1e} t/h"
        return metrics, violation, "iron_not_conserved", detail
    if not ((fe_error := iron_balance_error_tph(project, result)) <= tol):
        detail = f"balanço de Fe {fe_error:.1e} t/h > {tol:.1e} t/h"
        return metrics, violation, "iron_not_conserved", detail
    return metrics, violation, None if violation == 0 else "spec", ""


def _comminution_kwh_t(
    grinding: Project, values: Mapping[str, float], t: Topology, primary_kw: float | None
) -> float | None:
    """(Moinho primário + moinhos de remoagem) / alimentação nova de sólidos [kWh/t]."""
    if primary_kw is None:
        mill = next((u for u in grinding.units if u.id == PRIMARY_MILL), None)
        if mill is None or "power_kw" not in mill.params:
            return None
        primary_kw = float(mill.params["power_kw"])
    regrind = sum(
        values[v.name] for v in design_variables(t) if v.equipment_type == "grinding.ball_mill_hf"
    )
    fresh = sum(sum(map(sum, f.solids_tph)) for f in grinding.feeds)
    return (primary_kw + regrind) / fresh


def _active(request: ConcentrationRequest, m: AlternativeMetrics) -> list[str]:
    out = []
    if m.fe_grade_percent <= request.min_fe_percent * (1 + ACTIVE_BAND):
        out.append(f"Fe ≥ {request.min_fe_percent:g} %: ativa")
    if m.sio2_grade_percent >= request.max_sio2_percent * (1 - ACTIVE_BAND):
        out.append(f"SiO2 ≤ {request.max_sio2_percent:g} %: ativa")
    if m.p80_um is not None and m.p80_um >= _limit_p80(request) * (1 - ACTIVE_BAND):
        out.append(f"P80 ≤ {_limit_p80(request):.4g} µm: ativa")
    rec = request.min_fe_recovery_percent
    if rec and m.fe_recovery_percent <= rec * (1 + ACTIVE_BAND):
        out.append(f"recuperação de Fe ≥ {rec:g} %: ativa")
    return out


def _notes(t: Topology) -> list[str]:
    ranges = "; ".join(f"{v.name} de {v.low:g} a {v.high:g}" for v in design_variables(t))
    return [
        f"Faixas das variáveis de projeto (hipótese, origem D): {ranges}. Variáveis inteiras "
        "(células, espirais) são arredondadas ao inteiro mais próximo dentro da busca.",
        "Moagem primária fixa (projeto da Etapa 1), acoplada pelo overflow do ciclone.",
        f"P80 do produto aceito até {100 * P80_ALLOWANCE:g}% acima do pedido (hipótese, "
        "origem D: a tolerância padrão da Etapa 1).",
        "Espécies: a de maior teor de Fe é a valiosa, a outra é a ganga; parâmetros por "
        "espécie da flotação e da separação magnética de exemplo (origem D).",
        "Diluição só na entrada da concentração, para "
        + ", ".join(f"{k} {v:g}%" for k, v in ENTRY_SOLIDS_PERCENT.items())
        + " de sólidos (hipótese, origem D); sem diluição entre estágios.",
        "Energia reportada: só a de cominuição (moinho primário + remoagem); flotação, "
        "separação magnética e espirais não têm modelo de energia.",
    ]


def _de_budget(budget: int, n_dims: int) -> tuple[int, int]:
    """popsize e maxiter da differential_evolution para ~`budget` avaliações nominais.

    A população é max(5, popsize·n) (regra da SciPy) com popsize 2; maxiter =
    budget // população − 1 (mínimo 0), então população·(maxiter + 1) ≤ budget, salvo
    quando o orçamento não paga nem uma geração (aí roda só a inicial).
    """
    popsize = 2
    population = max(5, popsize * n_dims)
    return popsize, max(0, budget // population - 1)


def evaluate_candidate(
    t: Topology,
    grinding: Project,
    request: ConcentrationRequest,
    *,
    seed: int,
    budget: int,
    entry_flows: tuple[float, float] | None = None,
    grinding_power_kw: float | None = None,
) -> Alternative | RejectedCandidate:
    """Otimiza as variáveis de projeto de `t` acoplada a `grinding` e confere a especificação.

    Métodos: `request.search_method`; differential_evolution com popsize/maxiter de
    `_de_budget`, os outros via `run_search` com `budget` avaliações. Toda exceção do solver
    num ponto o torna inviável. Entre os pontos viáveis vence a maior recuperação de Fe;
    empate, a menor energia de cominuição.
    """
    variables = design_variables(t)
    product = product_port(t)
    bounds = [(v.low, v.high) for v in variables]
    points: list[_Point] = []

    def values_of(x: NDArray[np.float64]) -> dict[str, float]:
        return {
            v.name: float(round(xi)) if v.integer else float(xi)
            for v, xi in zip(variables, x, strict=True)
        }

    def run(values: dict[str, float]) -> tuple[Project, SimulationResult, _Point]:
        project = build_candidate_project(
            t, grinding, values, grinding_overflow=GRINDING_OVERFLOW, entry_flows=flows
        )
        result = simulate(project)
        metrics, violation, failure, detail = _check_candidate(request, project, result, product)
        return project, result, _Point(values, metrics, violation, failure, detail)

    def objective(x: NDArray[np.float64], /) -> float:
        values = values_of(x)
        try:
            point = run(values)[2]
        except _SOLVER_ERRORS as error:
            points.append(_Point(values, None, float("inf"), "no_convergence", str(error)))
            return FAILED
        points.append(point)
        if point.failure is None and point.metrics is not None:
            return -point.metrics.fe_recovery_percent
        return PENALTY * (1 + point.violation)  # só guia a busca; nunca vira solução

    try:
        flows = entry_flows or _overflow_flows(grinding, GRINDING_OVERFLOW)
    except _SOLVER_ERRORS as error:
        return _rejected(t, request, [_Point({}, None, float("inf"), "no_convergence", str(error))])
    if request.search_method == "differential_evolution":
        popsize, maxiter = _de_budget(budget, len(variables))
        differential_evolution(
            objective, bounds, seed=seed, polish=False, popsize=popsize, maxiter=maxiter
        )
    else:
        run_search(request.search_method, objective, bounds, seed=seed, budget=budget)

    def energy(p: _Point) -> float:
        e = _comminution_kwh_t(grinding, p.values, t, grinding_power_kw)
        return float("inf") if e is None else e

    feasible = [(p, m) for p in points if p.failure is None and (m := p.metrics) is not None]
    feasible.sort(key=lambda pm: (-pm[1].fe_recovery_percent, energy(pm[0])))
    unconfirmed: list[_Point] = []  # viáveis na busca que falharam na reconfirmação
    for best, _ in feasible:
        try:  # reconfirmação: uma simulação nova do projeto exportado
            project, _, confirmed = run(best.values)
        except _SOLVER_ERRORS as error:
            unconfirmed.append(_Point(best.values, None, 0.0, "no_convergence", str(error)))
            continue
        if confirmed.failure is not None:
            unconfirmed.append(confirmed)
        if confirmed.failure is None and confirmed.metrics is not None:
            e = _comminution_kwh_t(grinding, best.values, t, grinding_power_kw)
            metrics = confirmed.metrics.model_copy(update={"comminution_energy_kwh_t": e})
            return Alternative(
                topology_id=t.id,
                description=t.description,
                project=project,
                metrics=metrics,
                design_variables=best.values,
                active_constraints=_active(request, metrics),
                experimental=_notes(t),
                missing_data=[],
            )
    if unconfirmed:
        return _unconfirmed(t, unconfirmed, feasible[0][1])
    return _rejected(t, request, points)


def _unconfirmed(t: Topology, failed: list[_Point], m: AlternativeMetrics) -> RejectedCandidate:
    """Pontos viáveis na busca que a reconfirmação não manteve: o código diz o que falhou."""
    first = failed[0]
    code = "iron_not_conserved" if first.failure == "iron_not_conserved" else "no_convergence"
    reason = (
        f"{len(failed)} ponto(s) viável(is) na busca não se confirmaram na reconfirmação "
        f"(re-simulação do projeto exportado): {first.detail or first.failure}."
    )
    return RejectedCandidate(
        topology_id=t.id,
        description=t.description,
        reason_code=code,
        reason=reason,
        best_values=_best_values(m),
    )


def _best_values(m: AlternativeMetrics) -> dict[str, float]:
    return {
        "fe_grade_percent": m.fe_grade_percent,
        "sio2_grade_percent": m.sio2_grade_percent,
        "fe_recovery_percent": m.fe_recovery_percent,
        **({} if m.p80_um is None else {"p80_um": m.p80_um}),  # sem P80 fora da malha
    }


def _rejected(
    t: Topology, request: ConcentrationRequest, points: list[_Point]
) -> RejectedCandidate:
    """Motivo da recusa com os números do ponto convergido mais perto da especificação."""
    converged = [(p, m) for p in points if (m := p.metrics) is not None]
    balanced = [pm for pm in converged if pm[0].failure != "iron_not_conserved"]
    if not converged:
        code = "no_convergence"
        detail = points[-1].detail if points else "nenhum ponto avaliado"
        reason = f"Nenhum dos {len(points)} pontos avaliados convergiu ({detail})."
        return RejectedCandidate(
            topology_id=t.id, description=t.description, reason_code=code, reason=reason
        )
    closest, m = min(balanced or converged, key=lambda pm: pm[0].violation)
    best_values = _best_values(m)
    p80 = "fora da malha" if m.p80_um is None else f"{m.p80_um:.1f} µm"
    rec = request.min_fe_recovery_percent
    rec_target = f" (alvo ≥ {rec:g} %)" if rec else ""
    reached = (
        f"melhor ponto: Fe {m.fe_grade_percent:.2f} % (alvo ≥ {request.min_fe_percent:g} %), "
        f"SiO2 {m.sio2_grade_percent:.2f} % (alvo ≤ {request.max_sio2_percent:g} %), "
        f"recuperação de Fe {m.fe_recovery_percent:.1f} %{rec_target}, P80 {p80} "
        f"(limite {_limit_p80(request):.4g} µm)"
    )
    if not balanced:
        code = "iron_not_conserved"
        reason = f"Nenhum ponto convergido fechou o balanço ({closest.detail}); {reached}."
    else:
        others = {k: v for k, v in _violations(request, m).items() if k != "p80"}
        code = "p80_not_met" if not any(others.values()) else "spec_unreachable"
        reason = f"Especificação não atingida em {len(points)} pontos avaliados; {reached}."
    return RejectedCandidate(
        topology_id=t.id,
        description=t.description,
        reason_code=code,
        reason=reason,
        best_values=best_values,
    )
