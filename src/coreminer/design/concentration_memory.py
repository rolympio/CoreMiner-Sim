"""Memória de cálculo da síntese de concentração: o necessário para reproduzir e auditar."""

import hashlib
from typing import Any

from coreminer.design import optimize, search
from coreminer.design.concentration_schema import ConcentrationRequest, ConcentrationResult
from coreminer.design.evaluate import P80_ALLOWANCE, residual_tolerance_tph
from coreminer.design.memory import calc_memory, git_state, software_version
from coreminer.design.synthesize import NOTES, VALIDATION_NOTICE, grinding_request
from coreminer.design.topology import generate_topologies, rules_description, rules_from_request

ORIGIN_D = [
    "Gramática de topologias e seus limites de estágios (hipótese, origem D).",
    "Parâmetros de exemplo da flotação, da separação magnética e das espirais (origem D).",
    "Faixas das variáveis de projeto de cada candidato (origem D).",
    "Diluição só na entrada da concentração (origem D).",
    f"Folga de {100 * P80_ALLOWANCE:g}% no P80 do produto (origem D).",
    "Regra de resíduo global da Etapa 1 aplicada à polpa da alimentação nova (origem D).",
    "Pré-checagem do pedido na reta de mistura das duas espécies (origem D).",
]


def grammar_version() -> str:
    """Hash curto (sha1) do texto das regras: muda quando a gramática muda."""
    text = "\n".join(rules_description()).encode()
    return hashlib.sha1(text, usedforsecurity=False).hexdigest()[:8]


def concentration_memory(
    request: ConcentrationRequest, result: ConcentrationResult
) -> dict[str, Any]:
    """Requisição, versões, gramática, topologias, busca, tolerâncias e origem D (JSON)."""
    rules = rules_from_request(request)
    topologies = generate_topologies(rules)
    grinding = result.grinding
    status = None if grinding is None else grinding.status
    notes = {
        "infeasible": "Moagem primária inviável na Etapa 1: nenhum candidato foi avaliado.",
        "no_grinding_needed": "Alimentação já mais fina que o P80 do produto (moagem "
        "desnecessária na Etapa 1); a síntese desta etapa exige uma moagem primária, então "
        "nenhum candidato foi avaliado.",
    }
    return {
        "status": result.status,
        # A requisição inteira: ConcentrationRequest.model_validate(memória["request"]) a refaz.
        "request": request.model_dump(mode="json"),
        "software": {
            "name": "coreminer",
            "version": software_version(),
            **git_state(),
            "dirty_scope": "dirty cobre só a pasta do pacote (src/coreminer).",
        },
        "grammar": {
            "version": grammar_version(),
            "rules": rules_description(),
            "rules_used": {
                "max_flotation_stages": rules.max_flotation_stages,
                "max_scavengers": rules.max_scavengers,
                "max_regrinds": rules.max_regrinds,
                "allowed": None if rules.allowed is None else sorted(rules.allowed),
                "forbidden": sorted(rules.forbidden),
                "magnetic_possible": rules.magnetic_possible,
            },
        },
        "topologies": {
            "id_rule": "id = hash sha1 curto (8 hex) da estrutura em ordem canônica",
            "generated": [{"id": t.id, "description": t.description} for t in topologies],
            "evaluated_ids": result.search.get("evaluated_ids", []),
            "n_generated": len(topologies),
            "n_evaluated": result.search.get("n_evaluated", 0),
            "n_alternatives": len(result.alternatives),
            "n_rejected": len(result.rejected),
            "ranking": [a.topology_id for a in result.alternatives],
            "pareto_ids": result.pareto_ids,
        },
        "search": {
            "method": search.DESCRIPTIONS[request.search_method],
            "seed": request.seed,
            "evaluations_per_candidate": request.evaluations_per_candidate,
            "evaluations_note": "nominais (no mínimo uma população da evolução diferencial, "
            "max(5, 2n) pontos)",
            "max_candidates": request.max_candidates,
            "time_budget_s": request.time_budget_s,
            "stopped_by": result.stopped_by,
            **{k: v for k, v in result.search.items() if k.startswith("grinding_")},
        },
        "tolerances": {
            "p80_allowance": P80_ALLOWANCE,
            "p80_rule": "P80 do produto ≤ product_p80_um × (1 + p80_allowance); hipótese, origem D",
            "global_residual_tph": residual_tolerance_tph(request),
            "global_residual_rule": f"max({optimize.MIN_GLOBAL_RESIDUAL_TPH:g} t/h, "
            f"{optimize.RESIDUAL_RELATIVE:g} × (sólidos + água) da alimentação nova), "
            "também para o balanço de Fe; hipótese, origem D",
        },
        "grinding": {
            "infeasible": status == "infeasible",
            "not_needed": status == "no_grinding_needed",
            "note": notes.get(status or ""),
            "memory": None
            if grinding is None
            else calc_memory(grinding_request(request), grinding),
        },
        "origin_d": ORIGIN_D,
        "experimental": result.experimental or NOTES,
        "validation_notice": VALIDATION_NOTICE,
        "energy_scope": "Só a energia de cominuição; flotação, separação magnética e "
        "espirais não têm modelo de energia.",
    }
