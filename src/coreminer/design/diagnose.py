"""Diagnóstico de projetos inviáveis: restrição ativa, números e o que poderia ser relaxado.

Só descreve; nunca altera a requisição nem aplica relaxamentos.
"""

from enum import Enum
from typing import Any

from coreminer.design.schema import DesignRequest
from coreminer.design.search import DETERMINISTIC


class Reason(Enum):
    TARGET_BELOW_GRID = "target_below_grid"
    FEED_OFF_GRID = "feed_off_grid"
    POWER_LIMIT = "power_limit"
    POWER_RANGE = "power_range"
    NO_CONVERGENCE = "no_convergence"
    MASS_RESIDUAL = "mass_residual"
    CYCLONE_OUT_OF_RANGE = "cyclone_out_of_range"
    SPEC_UNREACHABLE = "spec_unreachable"
    SEARCH_BUDGET = "search_budget"
    CONFIRM_CAP = "confirm_cap"


def _best(facts: dict[str, Any]) -> str:
    best = facts.get("best_p80_um")
    return (
        "nenhum ponto avaliado teve P80 mensurável"
        if best is None
        else (f"melhor P80 obtido {best:.3f} µm")
    )


def diagnose(request: DesignRequest, reason: Reason, **facts: Any) -> list[str]:
    """Mensagens em português para um projeto inviável. `facts` traz os números do motivo."""
    target, tol = request.target_p80_um, 100 * request.p80_tolerance
    method = request.search_method
    lines: list[str]
    match reason:
        case Reason.TARGET_BELOW_GRID:
            smallest = min(request.apertures_um)
            lines = [
                f"Restrição ativa: malha de peneiras. O P80 alvo de {target:g} µm está abaixo "
                f"da menor abertura da malha ({smallest:g} µm), onde o P80 do produto não é "
                "mensurável. Poderia ser relaxado: aumentar o P80 alvo ou acrescentar à malha "
                "peneiras mais finas que o alvo."
            ]
        case Reason.FEED_OFF_GRID:
            lines = [
                "Restrição ativa: malha de peneiras. O F80 da alimentação não é mensurável "
                "com as aberturas informadas. Poderia ser relaxado: acrescentar peneiras "
                "mais grossas à malha ou revisar a distribuição da alimentação."
            ]
        case Reason.POWER_LIMIT:
            lines = [
                f"Restrição ativa: potência máxima do moinho de {facts['limit_kw']:.0f} kW. "
                f"Bond estima {facts['needed_kw']:.0f} kW para P80 {target:g} µm; "
                f"{_best(facts)}. Poderia ser relaxado: aumentar o limite de potência "
                "(ou usar mais de um moinho), aumentar o P80 alvo ou a tolerância."
            ]
        case Reason.POWER_RANGE:
            lines = [
                f"Restrição ativa: faixa de potência da busca, até {facts['limit_kw']:.0f} kW "
                "(energia específica máxima vezes a alimentação nova; hipótese de projeto, "
                f"origem D). O melhor ponto ficou no teto da faixa; {_best(facts)}. Poderia ser "
                "relaxado: informar max_mill_power_kw acima do teto (a busca vai até ele), "
                "aumentar o P80 alvo ou a tolerância."
            ]
        case Reason.NO_CONVERGENCE:
            lines = [
                "Restrição ativa: convergência da simulação. Nenhum ponto candidato "
                "convergiu no solver de circuito fechado. Poderia ser relaxado: revisar a "
                "alimentação e os dados do moinho; o resultado não foi forçado."
            ]
        case Reason.MASS_RESIDUAL:
            lines = [
                "Restrição ativa: resíduo global de massa da simulação acima da tolerância de "
                f"{facts['residual_tph']:.1e} t/h na maior parte dos pontos. É um limite numérico "
                "do solver, não do circuito: a tolerância é relativa à polpa da alimentação nova, "
                "com piso de 1e-6 t/h (hipótese, origem D). Poderia ser revisto: a escala ou a "
                "distribuição da alimentação; o resultado não foi forçado."
            ]
        case Reason.CYCLONE_OUT_OF_RANGE:
            lines = [
                "Restrição ativa: bateria de hidrociclones fora da faixa de pressão/corte "
                "no modelo Plitt. Poderia ser relaxado: aceitar outra faixa de pressão, "
                "outra tolerância de P80 ou outro P80 alvo."
            ]
        case Reason.SPEC_UNREACHABLE:
            lines = [
                f"Restrição ativa: P80 {target:g} µm ± {tol:g}% com carga circulante "
                f"até {facts['max_load_percent']:.0f}% "
                f"({request.circulating_load_limit_origin()}); {_best(facts)}. "
                "Poderia ser relaxado: aumentar a tolerância de P80, o P80 alvo ou o limite "
                f"de carga circulante (busca: {method})."
            ]
        case Reason.SEARCH_BUDGET:
            seed = (
                " (a semente não muda este método, que é determinístico)"
                if method in DETERMINISTIC
                else ", ou repetir com outra semente"
            )
            lines = [
                f"A busca ({method}) não encontrou ponto viável ({_best(facts)}; alvo "
                f"{target:g} µm ± {tol:g}%), mas isso não prova inviabilidade física: o "
                f"orçamento de {facts['evaluation_budget']} avaliações desta busca pode ter "
                "sido pequeno. Pela requisição (e pela API) ele é fixo no padrão de 624 "
                "avaliações; só muda chamando design_grinding diretamente (popsize/maxiter). "
                "Na prática: tentar outro método de busca "
                f"(search_method; ver docs/models/metodos_de_busca.md){seed}."
            ]
        case Reason.CONFIRM_CAP:
            lines = [
                "A confirmação com a bateria Plitt parou no limite de "
                f"{request.max_confirm_simulations} simulações sem projeto viável; isso não "
                "prova inviabilidade física. Poderia ser relaxado: aumentar "
                "max_confirm_simulations (mais tempo de cálculo)."
            ]
    return [*lines, *facts.get("details", [])]
