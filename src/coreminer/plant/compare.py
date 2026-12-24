"""Comparação de variantes do estudo de planta, ordenadas por uma métrica escolhida.

Cada variante é um conjunto de chaves que substitui as da base (chave inteira, não mescla).
O ranking é relativo aos valores informados: sem preço e tarifa, só kWh/t é comparável.
"""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from coreminer.plant.study import PlantStudyRequest, run_plant_study

Metric = Literal["kwh_per_t", "opex_per_t", "capex_total"]


class Variant(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    overrides: dict[str, Any] = {}


class CompareRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base: PlantStudyRequest
    variants: list[Variant] = Field(min_length=1, max_length=20)
    metric: Metric = "kwh_per_t"


class VariantResult(BaseModel):
    name: str
    kwh_per_t: float
    annual_kwh: float
    capex_total: float  # equipamentos + adicionais
    opex_per_t: float  # energia + pessoal + itens; só o que foi informado
    value: float  # a métrica escolhida
    rank: int


def compare_variants(req: CompareRequest) -> list[VariantResult]:
    base = req.base.model_dump(mode="json")
    names = [v.name for v in req.variants]
    if len(set(names)) != len(names):
        raise ValueError("nomes de variantes repetidos")
    rows: list[tuple[str, float, float, float, float]] = []
    for v in req.variants:
        study = run_plant_study(PlantStudyRequest.model_validate(base | v.overrides))
        feed = study.request.criteria.annual_feed_t
        opex = (study.energy_cost_annual or 0.0) + study.personnel_cost_annual
        opex += study.opex_items_annual
        rows.append(
            (
                v.name,
                study.energy.kwh_per_t_feed,
                study.energy.annual_kwh,
                study.capex_grand_total,
                opex / feed,
            )
        )
    pick = {"kwh_per_t": 1, "capex_total": 3, "opex_per_t": 4}[req.metric]
    ranked = sorted(range(len(rows)), key=lambda i: rows[i][pick])
    rank = {i: r for r, i in enumerate(ranked, 1)}
    return [
        VariantResult(
            name=n,
            kwh_per_t=k,
            annual_kwh=a,
            capex_total=c,
            opex_per_t=o,
            value=rows[i][pick],
            rank=rank[i],
        )
        for i, (n, k, a, c, o) in enumerate(rows)
    ]
