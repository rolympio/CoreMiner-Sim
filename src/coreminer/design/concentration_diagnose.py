"""Poda e diagnóstico do pedido de concentração: restrição ativa, números e o que relaxar.

Só descreve; nunca altera o pedido nem aplica relaxamentos.
"""

from enum import Enum
from typing import Any

from coreminer.design.concentration_schema import ConcentrationRequest


class ConcentrationReason(Enum):
    FE_ABOVE_CEILING = "fe_above_ceiling"
    SIO2_INCONSISTENT_WITH_FE = "sio2_inconsistent_with_fe"
    SPECIES_COUNT = "species_count"
    PRODUCT_P80_BELOW_GRID = "product_p80_below_grid"
    NO_TOPOLOGY = "no_topology"
    NO_FEASIBLE = "no_feasible"
    TIME_BUDGET = "time_budget"
    CANDIDATE_CAP = "candidate_cap"


_HYP = (
    "Pré-checagem na reta de mistura das duas espécies (condição necessária, hipótese, origem D; "
    "não garante a planta)."
)


def _n(x: float, fmt: str = "g") -> str:
    return format(x, fmt).replace(".", ",")


def _num(x: float | None) -> str:
    return "não informado" if x is None else _n(x, ".2f")


def check_request(request: ConcentrationRequest) -> list[str]:
    """Motivos de o pedido inteiro ser inviável (vazia = segue). Não simula nada.

    Reta de mistura (hipótese de pré-checagem, origem D): o concentrado só pode ser mistura das
    duas espécies, teor(f) = g + f·(v − g) para a fração mássica f da espécie rica, f em [0, 1].
    O pedido é viável sse algum f atende Fe ≥ mínimo e SiO2 ≤ máximo; é condição necessária,
    não suficiente (a simulação ainda decide).
    """
    sp = request.species
    if len(sp) != 2:
        return [
            f"Restrição ativa: número de espécies. O pedido tem {len(sp)} espécies, mas nesta "
            "etapa o construtor só aceita 2 espécies (uma espécie de ferro e a ganga); é uma "
            "limitação documentada da Etapa 2. Poderia ser relaxado: agrupar o minério em uma "
            "espécie de ferro e uma de ganga."
        ]
    # fe_percent / sio2_percent nunca são None aqui: o esquema já exige.
    rich, gangue = sorted(sp, key=lambda s: -(s.fe_percent or 0.0))
    v_fe, g_fe = rich.fe_percent or 0.0, gangue.fe_percent or 0.0
    v_s, g_s = rich.sio2_percent or 0.0, gangue.sio2_percent or 0.0
    if v_fe == g_fe:
        return [
            f"Restrição ativa: espécies. As duas espécies têm o mesmo teor de Fe ({_n(v_fe)} %); "
            "sem uma espécie mais rica não há o que concentrar. Poderia ser relaxado: informar "
            "teores de Fe diferentes."
        ]

    msgs: list[str] = []
    min_fe, max_s = request.min_fe_percent, request.max_sio2_percent
    if min_fe > v_fe:
        msgs.append(
            f"{_HYP} Restrição ativa: Fe mínimo do concentrado de "
            f"{_n(min_fe)} %. Nenhum produto passa "
            f"do teor de Fe da espécie mais rica ({rich.id}: {_n(v_fe)} %). Poderia ser "
            f"relaxado: reduzir o Fe mínimo a no máximo {_n(v_fe)} % ou rever o teor da espécie."
        )
    else:
        f_fe = max(0.0, (min_fe - g_fe) / (v_fe - g_fe))  # Fe cresce com f
        d = v_s - g_s
        if d == 0:
            s_lo, s_hi = (0.0, 1.0) if g_s <= max_s else (1.0, 0.0)
        elif d < 0:
            s_lo, s_hi = max(0.0, (g_s - max_s) / -d), 1.0
        else:
            s_lo, s_hi = 0.0, min(1.0, (max_s - g_s) / d) if max_s >= g_s else -1.0
        if max(f_fe, s_lo) > min(1.0, s_hi):
            best = min(g_s + f * d for f in (f_fe, 1.0))  # linear: extremos do intervalo de Fe
            if d < 0:
                sio2_part = f"a SiO2 exige f ≥ {_n((g_s - max_s) / -d, '.3f')}"
            elif d > 0 and max_s >= g_s:
                sio2_part = f"a SiO2 exige f ≤ {_n((max_s - g_s) / d, '.3f')}"
            else:  # d == 0 com ganga acima do máximo, ou máximo abaixo da SiO2 da ganga
                sio2_part = (
                    f"nenhuma mistura atende a SiO2 (a menor SiO2 possível é a da ganga, "
                    f"{_n(min(g_s, v_s))} %)"
                )
            msgs.append(
                f"{_HYP} Restrição ativa: SiO2 máxima de {_n(max_s)} % junto com Fe mínimo de "
                f"{_n(min_fe)} %. Na mistura de {rich.id} e {gangue.id}, o Fe exige "
                f"f ≥ {_n(f_fe, '.3f')} (fração da espécie rica) e {sio2_part}; "
                f"não há f em [0, 1] que atenda os dois. Com o Fe exigido, a melhor SiO2 "
                f"alcançável é {_n(best, '.2f')} %. Poderia ser relaxado: aumentar a SiO2 "
                "máxima ou reduzir o Fe mínimo."
            )
    smallest = min(request.apertures_um)
    if request.product_p80_um < smallest:
        msgs.append(
            f"Restrição ativa: malha de peneiras. O P80 do produto de {_n(request.product_p80_um)}"
            f" µm está abaixo da menor abertura da malha ({_n(smallest)} µm), onde o P80 não é "
            "mensurável. Poderia ser relaxado: aumentar o P80 do produto ou acrescentar à malha "
            "peneiras mais finas."
        )
    return msgs


def concentration_diagnosis(
    request: ConcentrationRequest, reason: ConcentrationReason, **facts: Any
) -> list[str]:
    """Mensagens em português para uma síntese sem resultado. `facts` traz os números."""
    spec = f"Fe ≥ {_n(request.min_fe_percent)} % e SiO2 ≤ {_n(request.max_sio2_percent)} %" + (
        f" e recuperação de Fe ≥ {_n(request.min_fe_recovery_percent)} %"
        if request.min_fe_recovery_percent is not None
        else ""
    )
    ev, tot = facts.get("evaluated", "n/d"), facts.get("total", "n/d")
    match reason:
        case ConcentrationReason.NO_TOPOLOGY:
            allowed = facts.get("allowed", request.allowed_technologies)
            forbidden = facts.get("forbidden", request.forbidden_technologies)
            stages = facts.get("max_stages", request.max_flotation_stages)
            lines = [
                "Restrição ativa: tecnologias e limites de estágios. Os filtros do pedido "
                f"(permitidas: {'todas' if allowed is None else ', '.join(allowed) or 'nenhuma'}; "
                f"proibidas: {', '.join(forbidden) or 'nenhuma'}; flotação até {stages} "
                "estágios) não deixaram nenhum circuito candidato. Poderia ser relaxado: "
                "liberar alguma tecnologia de concentração ou ampliar os limites de estágios."
            ]
        case ConcentrationReason.NO_FEASIBLE:
            lines = [
                f"Restrição ativa: especificação do concentrado ({spec}). Nenhum dos "
                f"{facts.get('n_evaluated', 'n/d')} candidatos avaliados a atendeu. O melhor foi "
                f"{facts.get('best_topology_id', 'não informado')}, com Fe "
                f"{_num(facts.get('best_fe'))} % e SiO2 {_num(facts.get('best_sio2'))} %. "
                "Poderia ser relaxado: o Fe mínimo, a "
                "SiO2 máxima ou a recuperação mínima, ou liberar mais estágios e tecnologias; "
                "nada foi alterado."
            ]
        case ConcentrationReason.TIME_BUDGET:
            lines = [
                f"A lista foi interrompida pelo teto de tempo de {_n(request.time_budget_s)} s "
                f"({ev} de {tot} candidatos avaliados); isso não prova inviabilidade. O "
                "resultado com corte por tempo não é reproduzível, mesmo com a mesma semente: o "
                "conjunto avaliado depende da carga da máquina. Os circuitos são avaliados dos "
                "mais simples aos mais complexos, então o corte deixa de fora justamente os "
                "com limpadoras (cleaners), scavengers e remoagens e enviesa o ranking a favor "
                "dos circuitos simples. Poderia ser relaxado: aumentar time_budget_s."
            ]
        case ConcentrationReason.CANDIDATE_CAP:
            lines = [
                f"A lista foi cortada pelo teto de {request.max_candidates} candidatos "
                f"({ev} de {tot} avaliados); isso não prova inviabilidade. Os circuitos são "
                "avaliados dos mais simples aos mais complexos, então o corte deixa de fora os "
                "mais complexos (limpadoras, scavengers e remoagens) e enviesa o ranking a "
                "favor dos simples. Poderia ser relaxado: aumentar max_candidates."
            ]
        case _:  # motivos do pedido inteiro: ver check_request
            lines = check_request(request)
    return [*lines, *facts.get("details", [])]
