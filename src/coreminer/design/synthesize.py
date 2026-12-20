"""Orquestrador da síntese de circuitos de concentração (CCDS Etapa 2).

Moagem primária projetada uma vez pela Etapa 1; cada topologia da gramática é acoplada ao
overflow do ciclone dessa moagem e avaliada por `evaluate_candidate`, em ordem estável, com
tetos de candidatos e de tempo. Nunca altera o pedido.
"""

import time
from collections.abc import Callable
from typing import Any, Literal

from coreminer.design.concentration_diagnose import (
    ConcentrationReason,
    check_request,
    concentration_diagnosis,
)
from coreminer.design.concentration_schema import (
    Alternative,
    AlternativeMetrics,
    ConcentrationRequest,
    ConcentrationResult,
    RejectedCandidate,
)
from coreminer.design.evaluate import (
    _SOLVER_ERRORS,
    GRINDING_OVERFLOW,
    P80_ALLOWANCE,
    _violations,
    evaluate_candidate,
)
from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DesignRequest
from coreminer.design.topology import generate_topologies, rules_from_request
from coreminer.design.topology.build import _overflow_flows

VALIDATION_NOTICE = "Estimativa preliminar de engenharia; não validada com dados de planta."
NOTES = [
    VALIDATION_NOTICE,
    "Energia reportada: só a de cominuição (moinho primário + remoagem); flotação, "
    "separação magnética e espirais não têm modelo de energia.",
    "Ranking comparativo sob parâmetros de exemplo (hipótese, origem D): ordena por "
    "recuperação de Fe, desempate pela menor energia de cominuição, depois pelo id.",
    f"P80 do produto aceito até {100 * P80_ALLOWANCE:g}% acima do pedido (hipótese, origem D).",
]


def grinding_request(request: ConcentrationRequest) -> DesignRequest:
    """Pedido da Etapa 1: P80 alvo = P80 do produto, mesma alimentação, Wi, semente e método."""
    return DesignRequest(
        apertures_um=request.apertures_um,
        species=request.species,
        feed_solids_tph=request.feed_solids_tph,
        feed_solids_percent=request.feed_solids_percent,
        bond_wi_kwh_t=request.bond_wi_kwh_t,
        target_p80_um=request.product_p80_um,
        seed=request.seed,
        search_method=request.search_method,
    )


def _energy(a: Alternative) -> float:
    e = a.metrics.comminution_energy_kwh_t
    return float("inf") if e is None else e


def _pareto(alternatives: list[Alternative]) -> list[str]:
    """Não dominados em (recuperação de Fe ↑, teor de Fe ↑, energia ↓); iguais não se dominam."""

    def key(a: Alternative) -> tuple[float, float, float]:
        return (a.metrics.fe_recovery_percent, a.metrics.fe_grade_percent, -_energy(a))

    def dominates(p: Alternative, q: Alternative) -> bool:
        kp, kq = key(p), key(q)
        return all(x >= y for x, y in zip(kp, kq, strict=True)) and kp != kq

    return [a.topology_id for a in alternatives if not any(dominates(b, a) for b in alternatives)]


def _closeness(request: ConcentrationRequest, r: RejectedCandidate) -> float:
    """Violação normalizada do melhor ponto do rejeitado (a de evaluate); sem números, infinita."""
    bv = r.best_values
    if "fe_grade_percent" not in bv:
        return float("inf")
    m = AlternativeMetrics(
        fe_grade_percent=bv["fe_grade_percent"],
        sio2_grade_percent=bv["sio2_grade_percent"],
        fe_recovery_percent=bv["fe_recovery_percent"],
        mass_recovery_percent=0.0,
        p80_um=bv.get("p80_um"),
    )
    return sum(_violations(request, m).values())


def synthesize_circuit(
    request: ConcentrationRequest,
    *,
    popsize: int = 8,
    maxiter: int = 25,
    now: Callable[[], float] = time.monotonic,
) -> ConcentrationResult:
    """Moagem uma vez, enumera, avalia em ordem estável e ranqueia (ver o módulo).

    `popsize` e `maxiter` vão para `design_grinding`; `now` é o relógio do teto de tempo
    (o tempo conta desde o início, moagem incluída).
    """
    start = now()
    search: dict[str, Any] = {
        "search_method": request.search_method,
        "seed": request.seed,
        "evaluations_per_candidate": request.evaluations_per_candidate,
        "max_candidates": request.max_candidates,
        "time_budget_s": request.time_budget_s,
        "grinding_popsize": popsize,
        "grinding_maxiter": maxiter,
    }
    if problems := check_request(request):
        return ConcentrationResult(
            status="infeasible_request", diagnosis=problems, experimental=NOTES, search=search
        )
    topologies = generate_topologies(rules_from_request(request))
    search["n_topologies"] = len(topologies)
    if not topologies:
        return ConcentrationResult(
            status="infeasible_request",
            diagnosis=concentration_diagnosis(request, ConcentrationReason.NO_TOPOLOGY),
            experimental=NOTES,
            search=search,
        )
    grinding = design_grinding(grinding_request(request), popsize=popsize, maxiter=maxiter)
    if grinding.status != "ok" or grinding.project is None:
        if grinding.status == "no_grinding_needed":
            # Limitação desta etapa: a concentração só se acopla ao overflow de uma moagem.
            head = (
                "A alimentação nova já é mais fina que o P80 do produto de "
                f"{request.product_p80_um:g} µm (Etapa 1: moagem desnecessária). Nesta etapa a "
                "síntese só acopla a concentração ao overflow do ciclone de uma moagem "
                "primária; nenhum candidato foi avaliado e nenhum moinho foi inventado. "
                "Limitação documentada da Etapa 2."
            )
        else:
            head = (
                "Moagem primária sem projeto para o P80 do produto de "
                f"{request.product_p80_um:g} µm (Etapa 1, status {grinding.status}); nenhum "
                "candidato de concentração foi avaliado e nenhum outro moinho foi usado no lugar."
            )
        return ConcentrationResult(
            status="no_feasible",
            diagnosis=[head, *grinding.diagnosis],
            missing_data=grinding.missing_data,
            experimental=NOTES,
            grinding=grinding,
            search=search,
        )
    try:
        flows = _overflow_flows(grinding.project, GRINDING_OVERFLOW)
    except _SOLVER_ERRORS as error:
        return ConcentrationResult(
            status="no_feasible",
            diagnosis=[f"A moagem projetada não simulou de novo ({error})."],
            experimental=NOTES,
            grinding=grinding,
            search=search,
        )

    alternatives: list[Alternative] = []
    rejected: list[RejectedCandidate] = []
    evaluated: list[str] = []
    stopped_by: Literal["time", "max_candidates"] | None = None
    for t in topologies:
        if len(evaluated) >= request.max_candidates:
            stopped_by = "max_candidates"
            break
        if now() - start >= request.time_budget_s:
            stopped_by = "time"
            break
        out = evaluate_candidate(
            t,
            grinding.project,
            request,
            seed=request.seed,
            budget=request.evaluations_per_candidate,
            entry_flows=flows,
        )
        evaluated.append(t.id)
        if isinstance(out, Alternative):
            alternatives.append(out)
        else:
            rejected.append(out)

    alternatives.sort(key=lambda a: (-a.metrics.fe_recovery_percent, _energy(a), a.topology_id))
    rejected.sort(key=lambda r: (_closeness(request, r), r.topology_id))
    search |= {"n_evaluated": len(evaluated), "evaluated_ids": evaluated}

    diagnosis: list[str] = []
    if not alternatives and rejected:  # sem nenhum avaliado, só o corte se explica
        best = rejected[0]
        diagnosis += concentration_diagnosis(
            request,
            ConcentrationReason.NO_FEASIBLE,
            n_evaluated=len(evaluated),
            best_topology_id=best.topology_id,
            best_fe=best.best_values.get("fe_grade_percent"),
            best_sio2=best.best_values.get("sio2_grade_percent"),
            details=[best.reason],
        )
    if stopped_by is not None:
        reason = (
            ConcentrationReason.TIME_BUDGET
            if stopped_by == "time"
            else ConcentrationReason.CANDIDATE_CAP
        )
        diagnosis += concentration_diagnosis(
            request, reason, evaluated=len(evaluated), total=len(topologies)
        )
    return ConcentrationResult(
        status="ok" if alternatives else "no_feasible",
        alternatives=alternatives,
        rejected=rejected,
        pareto_ids=_pareto(alternatives),
        diagnosis=diagnosis,
        missing_data=grinding.missing_data,
        experimental=NOTES,
        grinding=grinding,
        search=search,
        stopped_by=stopped_by,
    )
