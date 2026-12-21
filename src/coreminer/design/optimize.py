"""Ponto operacional do circuito de moagem, com o simulador existente no laço."""

from dataclasses import dataclass, field
from math import log
from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy.optimize import brentq, differential_evolution

from coreminer.design import mill
from coreminer.design.circuit import (
    build_grinding_project,
    cyclone_feed,
    dilution_water_tph,
    grinding_project,
    with_battery,
)
from coreminer.design.completeness import completeness_report
from coreminer.design.cyclone import size_cyclone_battery
from coreminer.design.diagnose import Reason, diagnose
from coreminer.design.energy import bond_specific_energy_kwh_t, feed_f80_um
from coreminer.design.schema import (
    MAX_CIRCULATING_LOAD_PERCENT as MAX_CIRCULATING_LOAD_PERCENT,  # padrão, reexportado
)
from coreminer.design.schema import (
    CycloneDesign,
    DesignRequest,
    DesignResult,
)
from coreminer.design.search import DETERMINISTIC, evaluation_budget, run_search
from coreminer.project import PortRef, Project, SimulationResult, simulate
from coreminer.solver.fixed_point import ConvergenceError

# Restrições de viabilidade e faixas de busca. Origem D (hipóteses de engenharia, sem fonte).
# O limite de carga circulante vem de DesignRequest (padrão 400%, origem D).
# Resíduo global de massa aceito: relativo à polpa da alimentação nova (sólidos + água), com
# piso absoluto. 1e-8 é 10 vezes o termo relativo do próprio solver (solver/circuit.py).
MIN_GLOBAL_RESIDUAL_TPH = 1e-6
RESIDUAL_RELATIVE = 1e-8
CYCLONE_FEED_SOLIDS_PERCENT = (30.0, 60.0)
# Faixa de potência da busca sem limite pedido: energia específica × alimentação nova. Não usa
# o Wi (a energia do modelo HF não depende dele). 18 kWh/t é ~1,7× a energia HF achada no caso
# sintético (10,6 kWh/t) e dá nele a mesma faixa de antes (180 a 1800 kW a 100 t/h). Origem D.
SPECIFIC_ENERGY_RANGE_KWH_T = (1.8, 18.0)
D50C_RANGE_TARGET = (0.5, 3.0)  # múltiplos do P80 alvo
# Mesma faixa padrão de size_cyclone_battery, conferida também na simulação final. Origem D.
PRESSURE_BAND_KPA = (50.0, 150.0)
# Confirmação com Plitt (parâmetros numéricos, não físicos): correções do d50c alvo, passo
# máximo de cada correção e quantos pontos da busca tentar, do mais barato ao mais caro.
MAX_CORRECTIONS = 8
CORRECTION_STEP = (0.7, 1.5)
MAX_CONFIRM_CANDIDATES = 6
N_VARIABLES = 3  # potência, d50c, % de sólidos na alimentação do ciclone
CAP_EXCEEDED = "acima do limite de carga circulante"  # marca as rejeições por esse limite
RESIDUAL_EXCEEDED = "resíduo de massa"  # marca as rejeições pelo resíduo global
CONFIRM_CAP_HIT = "limite de simulações da confirmação atingido"
BAYESIAN_NOTE = (
    "Busca bayesiana (processo gaussiano + melhoria esperada) implementada neste projeto, sem "
    "biblioteca de referência: método experimental. A viabilidade continua decidida pela "
    "simulação e pela confirmação com Plitt."
)


def experimental_notes(request: DesignRequest) -> list[str]:
    """Premissas do projeto; o limite de carga circulante só é origem D se for o padrão."""
    return [
        "Moinho Herbst-Fuerstenau: cinética de exemplo (se1, ζ1, ζ2, β, γ, φ5), origem D, "
        "não calibrada para este minério.",
        "Ciclone de partição: nitidez 2 e 20% da água ao underflow, origem D.",
        f"Carga circulante máxima {request.effective_max_circulating_load_percent:.0f}% "
        f"({request.circulating_load_limit_origin()}).",
        f"Sólidos na alimentação do ciclone entre {CYCLONE_FEED_SOLIDS_PERCENT[0]:.0f}% e "
        f"{CYCLONE_FEED_SOLIDS_PERCENT[1]:.0f}%: limites de projeto, origem D.",
        "Busca com o ciclone de partição; o projeto final troca-o pela bateria Plitt e é "
        "re-simulado. A água de diluição supõe 20% de água ao underflow: com Plitt o % de "
        "sólidos real na alimentação do ciclone difere (ver o projeto).",
        mill.EXPERIMENTAL,
        *([] if request.max_mill_power_kw else [power_range_note()]),
        *([BAYESIAN_NOTE] if request.search_method == "bayesian" else []),
    ]


def power_range_note() -> str:
    low, high = SPECIFIC_ENERGY_RANGE_KWH_T
    return (
        f"Faixa de potência da busca: {low:g} a {high:g} kWh/t vezes a alimentação nova de "
        "sólidos, hipótese de projeto, origem D (sem limite de potência pedido; "
        "max_mill_power_kw a substitui)."
    )


def mill_notes(n_mills: int) -> list[str]:
    """Vários moinhos no dimensionamento, um só no circuito exportado."""
    if n_mills <= 1:
        return []
    return [
        f"O dimensionamento pede {n_mills} moinhos iguais em paralelo; o circuito exportado os "
        "representa como um único moinho HF equivalente, com a potência somada."
    ]


METHOD_NOTE = (
    "A energia específica é a melhor achada pelo método de busca e pelo orçamento usados, não "
    "um mínimo global provado: outro método ou outra semente pode achar outra."
)


def p80_band_note(request: DesignRequest, achieved_p80_um: float) -> str:
    """O P80 aceito pode estar em qualquer ponto da faixa de tolerância; o projeto não o centra."""
    target = request.target_p80_um
    return (
        f"P80 obtido {achieved_p80_um:.1f} µm para o alvo de {target:g} µm (desvio "
        f"{100 * (achieved_p80_um / target - 1):+.1f}%). O projeto aceita qualquer P80 na faixa "
        f"de tolerância de ±{100 * request.p80_tolerance:g}% do alvo; não o centra no alvo."
    )


def cap_notes(
    circulating_load_percent: float,
    limit: float,
    origin: str,
) -> list[str]:
    """Aviso quando o limite de carga circulante é a restrição ativa."""
    if circulating_load_percent < 0.95 * limit:
        return []
    return [
        f"Restrição ativa: carga circulante {circulating_load_percent:.0f}% no limite de "
        f"{limit:.0f}% ({origin}). A energia específica depende desse limite."
    ]


def residual_limit_tph(fresh_pulp_tph: float) -> float:
    """Tolerância do resíduo global para uma polpa nova (sólidos + água) [t/h]."""
    return max(MIN_GLOBAL_RESIDUAL_TPH, RESIDUAL_RELATIVE * fresh_pulp_tph)


def max_residual_tph(request: DesignRequest) -> float:
    """Tolerância do resíduo global de massa para esta alimentação [t/h]."""
    solids = sum(map(sum, request.feed_solids_tph))
    water = solids * (100 / request.feed_solids_percent - 1)
    return residual_limit_tph(solids + water)


@dataclass(frozen=True)
class _Point:
    power_kw: float
    d50c_um: float
    solids_percent: float
    p80_um: float
    circulating_load_percent: float
    sim: SimulationResult = field(compare=False, repr=False)


def _stream_tph(result: SimulationResult, unit: str, port: str) -> tuple[float, float | None]:
    ref = PortRef(unit=unit, port=port)
    stream = next(s for s in result.streams if s.source == ref)
    return stream.solids_tph, stream.p80_um


def _check(
    request: DesignRequest, project: Project, power: float, d50: float, pct: float | None
) -> _Point | str:
    """Simula; o motivo, se não convergir ou violar residual, carga circulante ou diluição.

    `pct` None pula a conferência da diluição (projeto final, que já tem a água).
    """
    try:
        result = simulate(project)
    except (ConvergenceError, ValueError) as error:  # UnitError é ValueError
        return f"a simulação não convergiu ({error})"
    _, p80 = _stream_tph(result, "ciclone", "overflow")
    under, _ = _stream_tph(result, "ciclone", "underflow")
    feed_tph, _ = _stream_tph(result, "caixa", "product")
    load = 100 * under / sum(map(sum, request.feed_solids_tph))
    if p80 is None:
        return "P80 do overflow não mensurável na malha de peneiras"
    if result.global_residual_tph > (tol := max_residual_tph(request)):
        return (
            f"{RESIDUAL_EXCEEDED} {result.global_residual_tph:.1e} t/h acima da tolerância "
            f"de {tol:.1e} t/h"
        )
    if load > (cap := request.effective_max_circulating_load_percent):
        origin = request.circulating_load_limit_origin()
        return f"carga circulante {load:.0f}% {CAP_EXCEEDED} de {cap:.0f}% ({origin})"
    if pct is not None and dilution_water_tph(request, feed_tph, pct) < 0:
        return f"{pct:.0f}% de sólidos no ciclone exige menos água do que a alimentação traz"
    return _Point(power, d50, pct or 0.0, p80, load, result)


def _evaluate(
    request: DesignRequest, power: float, d50: float, pct: float, rejected: list[str] | None = None
) -> _Point | None:
    # Sem diluição: o balanço de sólidos (P80, carga) não depende da água neste circuito.
    point = _check(request, grinding_project(request, power, d50, 0.0), power, d50, pct)
    if isinstance(point, str) and rejected is not None:
        rejected.append(point)
    return point if isinstance(point, _Point) else None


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


@dataclass(frozen=True)
class _Confirmed:
    project: Project
    cyclones: CycloneDesign
    point: _Point


@dataclass
class _Budget:
    """Simulações restantes da confirmação (`DesignRequest.max_confirm_simulations`)."""

    left: int


def _confirm(
    request: DesignRequest, power: float, d50c: float, pct: float, budget: _Budget
) -> _Confirmed | str:
    """Bateria Plitt no lugar do ciclone de partição, com correção do d50c alvo.

    A bateria é redimensionada sobre a alimentação do ciclone da última simulação, e o alvo
    é corrigido multiplicativamente: primeiro P80 alvo / P80, depois pela secante em escala
    log (o P80 responde menos que proporcionalmente ao corte). Devolve o motivo se falhar.
    Cada simulação com a bateria gasta uma unidade de `budget`; esgotado, devolve o motivo.
    (Cada uma vem com uma solução auxiliar da alimentação, e cada chamada com mais duas.)
    """
    base = build_grinding_project(request, power, d50c, pct)
    feed = cyclone_feed(base)
    target, previous = d50c, (d50c, float("nan"))  # (alvo, P80) da tentativa anterior
    for _ in range(MAX_CORRECTIONS):
        try:
            cyclones = size_cyclone_battery(feed, target, pressure_band_kpa=PRESSURE_BAND_KPA)
        except ValueError as error:
            return str(error)
        if budget.left <= 0:
            return CONFIRM_CAP_HIT
        budget.left -= 1
        project = with_battery(base, cyclones)
        point = _check(request, project, power, target, None)
        if isinstance(point, str):
            return f"com a bateria Plitt, {point}"
        shown = point.sim.unit_indicators["ciclone"]
        pressure = shown["Pressão (kPa)"]
        in_band = PRESSURE_BAND_KPA[0] <= pressure <= PRESSURE_BAND_KPA[1]
        if _in_tolerance(request, point.p80_um) and in_band:
            notes = [w for w in point.sim.warnings if w.startswith("ciclone:")]
            cyclones = cyclones.model_copy(
                update={
                    "pressure_kpa": pressure,
                    "d50c_um": shown["d50c (µm)"],
                    "warnings": cyclones.warnings + notes,
                }
            )
            return _Confirmed(project, cyclones, point)
        # P80 no alvo mas pressão fora da faixa: mesmo corte, bateria refeita sobre a
        # alimentação atual (a da busca tinha outra vazão de água).
        step = 1.0 if _in_tolerance(request, point.p80_um) else request.target_p80_um / point.p80_um
        if step != 1.0 and (dt := log(target / previous[0])) != 0:
            slope = log(point.p80_um / previous[1]) / dt
            if slope > 0:
                step **= 1 / slope
        previous = (target, point.p80_um)
        target *= min(max(step, CORRECTION_STEP[0]), CORRECTION_STEP[1])
        feed = cyclone_feed(project)
    low, high = PRESSURE_BAND_KPA
    return (
        f"após {MAX_CORRECTIONS} correções do corte, P80 {previous[1]:.1f} µm e pressão "
        f"{pressure:.0f} kPa (faixa {low:g} a {high:g} kPa)"
    )


def _summary(rejected: list[str], limit: float) -> list[str]:
    """Quantos pontos da busca caíram por convergência, carga circulante, resíduo ou outro."""
    if not rejected:
        return []
    conv = sum("convergiu" in r for r in rejected)
    cap = sum(CAP_EXCEEDED in r for r in rejected)
    residual = sum(RESIDUAL_EXCEEDED in r for r in rejected)
    return [
        f"Pontos da busca descartados: {len(rejected)} ({conv} sem convergir, {cap} por carga "
        f"circulante acima de {limit:.0f}%, {residual} por resíduo de massa, "
        f"{len(rejected) - conv - cap - residual} por outros motivos)."
    ]


def _mostly_residual(reasons: list[str]) -> bool:
    return 2 * sum(RESIDUAL_EXCEEDED in r for r in reasons) > len(reasons)


def _percents(chosen: float) -> list[float]:
    """% de sólidos no ciclone: o da busca primeiro, depois a faixa do mais denso ao mais
    diluído (com Plitt, polpa diluída pede ciclones maiores e a pressão cai)."""
    low, high = CYCLONE_FEED_SOLIDS_PERCENT
    return [chosen, *(p for p in np.arange(high, low - 1, -5.0).tolist() if abs(p - chosen) >= 1)]


def design_grinding(request: DesignRequest, *, popsize: int = 8, maxiter: int = 25) -> DesignResult:
    """Projeto de moagem (ver `_design`) com dados faltantes e premissas em todo resultado."""
    result = _design(request, popsize=popsize, maxiter=maxiter)
    missing, assumed = completeness_report(request)
    extra = [a for a in assumed if a not in result.experimental]
    method = request.search_method
    search: dict[str, Any] = {
        "search_method": method,
        "deterministic": method in DETERMINISTIC,
        "seed": request.seed,
        "seed_used": method not in DETERMINISTIC,
        "popsize": popsize,
        "maxiter": maxiter,
        "evaluation_budget": evaluation_budget(popsize, maxiter, N_VARIABLES),
    }
    search |= result.search
    return result.model_copy(
        update={
            "missing_data": missing,
            "experimental": result.experimental + extra,
            "search": search,
        }
    )


def _design(request: DesignRequest, *, popsize: int, maxiter: int) -> DesignResult:
    """Menor energia específica com P80 do overflow no alvo (restrição dura).

    A busca usa o ciclone de partição; cada ponto viável, do mais barato ao mais caro, é
    confirmado trocando-o pela bateria Plitt dimensionada (`_confirm`). O primeiro que passa
    é o resultado. `popsize` e `maxiter` vão para differential_evolution; os outros métodos
    (`request.search_method`) recebem o mesmo número nominal de avaliações,
    popsize·3·(maxiter + 1). Os testes usam valores menores para rodar rápido.
    """
    f80 = feed_f80_um(request)
    if f80 is None:
        return DesignResult(status="infeasible", diagnosis=diagnose(request, Reason.FEED_OFF_GRID))
    if request.target_p80_um < min(request.apertures_um):  # P80 não mensurável na malha
        return DesignResult(
            status="infeasible", diagnosis=diagnose(request, Reason.TARGET_BELOW_GRID)
        )
    bond = bond_specific_energy_kwh_t(request.bond_wi_kwh_t.value, f80, request.target_p80_um)
    if f80 <= request.target_p80_um:
        return DesignResult(
            status="no_grinding_needed", specific_energy_kwh_t=0.0, bond_check_kwh_t=bond
        )

    fresh_tph = sum(map(sum, request.feed_solids_tph))
    bond_kw = bond * fresh_tph
    low_e, high_e = SPECIFIC_ENERGY_RANGE_KWH_T
    hi = request.max_mill_power_kw or high_e * fresh_tph
    power_bounds = (min(low_e * fresh_tph, 0.5 * hi), hi)
    target = request.target_p80_um
    bounds = [
        power_bounds,
        (D50C_RANGE_TARGET[0] * target, D50C_RANGE_TARGET[1] * target),
        CYCLONE_FEED_SOLIDS_PERCENT,
    ]
    names = ("power_kw", "d50c_um", "cyclone_feed_solids_percent")
    search: dict[str, Any] = {
        "bounds": {n: [float(lo), float(up)] for n, (lo, up) in zip(names, bounds, strict=True)}
    }
    feasible: list[_Point] = []
    rejected: list[str] = []  # motivos dos pontos da busca descartados
    closest: list[_Point] = []  # o ponto avaliado com P80 mais perto do alvo
    worst = hi / fresh_tph  # qualquer ponto fora da tolerância custa mais que um dentro

    evaluations = [0]

    def objective(x: NDArray[np.float64], /) -> float:
        evaluations[0] += 1
        point = _evaluate(request, float(x[0]), float(x[1]), float(x[2]), rejected)
        if point is None:
            return 10 * worst + 1e3
        error = abs(point.p80_um / target - 1)
        if not closest or error < abs(closest[0].p80_um / target - 1):
            closest[:] = [point]
        if error <= request.p80_tolerance:
            feasible.append(point)
            return point.power_kw / fresh_tph
        return worst + 1e3 * error  # penalidade só guia a busca; nunca vira solução

    if request.search_method == "differential_evolution":
        differential_evolution(
            objective, bounds, seed=request.seed, polish=False, popsize=popsize, maxiter=maxiter
        )
    else:
        cap = evaluation_budget(popsize, maxiter, N_VARIABLES)
        run_search(request.search_method, objective, bounds, seed=request.seed, budget=cap)
    search["evaluations"] = evaluations[0]
    candidates = sorted(feasible, key=lambda p: p.power_kw)
    if candidates and (refined := _refine(request, candidates[0], power_bounds)):
        candidates = sorted([refined, *candidates], key=lambda p: p.power_kw)
    # Com Plitt a água ao underflow sobe e a carga circulante também: pontos de mais potência
    # (produto mais fino) podem caber no limite. Potências espaçadas de 5% ou mais.
    spread: list[_Point] = []
    for point in candidates:
        if _in_tolerance(request, point.p80_um) and (
            not spread or point.power_kw >= 1.05 * spread[-1].power_kw
        ):
            spread.append(point)
    failures: list[str] = []
    limit = request.effective_max_circulating_load_percent
    origin = request.circulating_load_limit_origin()
    capped_kw: list[float] = []  # pontos mais baratos descartados pelo limite de carga
    budget = _Budget(request.max_confirm_simulations)
    search["max_confirm_simulations"] = request.max_confirm_simulations
    for point, pct in (
        (p, x) for p in spread[:MAX_CONFIRM_CANDIDATES] for x in _percents(p.solids_percent)
    ):
        try:
            confirmed = _confirm(request, point.power_kw, point.d50c_um, pct, budget)
        except (ConvergenceError, ValueError) as error:  # simulações reais de dimensionamento
            confirmed = str(error)
        search["confirm_simulations"] = request.max_confirm_simulations - budget.left
        if isinstance(confirmed, str):
            if CAP_EXCEEDED in confirmed:
                capped_kw.append(point.power_kw)
            failures.append(
                f"{point.power_kw:.0f} kW, {pct:.0f}% de sólidos no ciclone: {confirmed}"
            )
            if confirmed == CONFIRM_CAP_HIT:
                break
            continue
        final = confirmed.point
        # Só conta como descartada a potência em que todos os % falharam (não a do resultado).
        capped = [
            f"Restrição ativa na confirmação com Plitt: o ponto de {kw:.0f} kW passou do "
            f"limite de carga circulante de {limit:.0f}% ({origin}). A energia específica "
            "depende desse limite."
            for kw in [kw for kw in capped_kw if kw != point.power_kw][:1]  # o mais barato
        ]
        feed = next(
            s for s in final.sim.streams if s.source == PortRef(unit="caixa", port="product")
        )
        sized = mill.size_mill(final.power_kw)
        return DesignResult(
            status="ok",
            mill=sized,
            cyclones=confirmed.cyclones,
            project=confirmed.project,
            achieved_p80_um=final.p80_um,
            circulating_load_percent=final.circulating_load_percent,
            cyclone_feed_solids_percent=feed.solids_percent,
            specific_energy_kwh_t=final.power_kw / fresh_tph,
            bond_check_kwh_t=bond,
            experimental=[
                *experimental_notes(request),
                p80_band_note(request, final.p80_um),
                *cap_notes(final.circulating_load_percent, limit, origin),
                *capped,
                *mill_notes(sized.n_mills),
                METHOD_NOTE,
            ],
            search=search,
        )
    best = closest[0] if closest else None
    facts: dict[str, Any] = {
        "best_p80_um": best.p80_um if best else None,
        "details": [*_summary(rejected, limit), *failures],
        "max_load_percent": limit,
        "limit_kw": hi,
        "needed_kw": bond_kw,
        "residual_tph": max_residual_tph(request),
        "evaluation_budget": evaluation_budget(popsize, maxiter, N_VARIABLES),
    }
    if not spread:  # nenhum ponto da busca dentro da tolerância
        at_top = best is not None and best.p80_um > target and best.power_kw >= 0.95 * hi
        if rejected and all("convergiu" in r for r in rejected):
            reason = Reason.NO_CONVERGENCE
        elif _mostly_residual(rejected):
            reason = Reason.MASS_RESIDUAL
        elif request.max_mill_power_kw and (at_top or bond_kw > hi):
            reason = Reason.POWER_LIMIT
        elif at_top and not request.max_mill_power_kw:
            reason = Reason.POWER_RANGE
        elif at_top or rejected:  # pontos rejeitados por motivo físico/de especificação
            reason = Reason.SPEC_UNREACHABLE
        else:  # nada rejeitado e nada no alvo: só então repetir a busca pode ajudar
            reason = Reason.SEARCH_BUDGET
    elif failures[-1].endswith(CONFIRM_CAP_HIT):  # a varredura parou no limite
        reason = Reason.CONFIRM_CAP
    elif all("convergiu" in f for f in failures):
        reason = Reason.NO_CONVERGENCE
    elif _mostly_residual(failures):
        reason = Reason.MASS_RESIDUAL
    elif capped_kw:
        reason = Reason.SPEC_UNREACHABLE
    else:
        reason = Reason.CYCLONE_OUT_OF_RANGE
    return DesignResult(
        status="infeasible",
        bond_check_kwh_t=bond,
        experimental=experimental_notes(request),
        diagnosis=diagnose(request, reason, **facts),
        search=search,
    )
