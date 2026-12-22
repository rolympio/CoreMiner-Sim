"""Modelos paramétricos de custo de usina de beneficiamento, nível 4 da hierarquia de preços.

Fonte: Camm, T.W., 1991, Simplified cost models for prefeasibility mineral evaluations,
U.S. Bureau of Mines Information Circular 9298 (NTIS PB92-157866). Sem DOI conhecido.
Coeficientes transcritos das Tabelas 23 a 26 (páginas 21 a 24), linha "Total", conferidos em
imagem ampliada do PDF escaneado. Forma: Y = A·X^B, com X em toneladas curtas/dia de
alimentação da usina.

Base e escopo (pp. 3 a 5 do relatório): dólares médios de 1989; deserto do sudoeste dos EUA;
capital a partir de preços de lista de equipamentos + 7,5% de frete; inclui engenharia,
gerenciamento da construção, imposto de venda (6%, Califórnia) e capital de giro de 2 meses de
OPEX. Por isso o capital NÃO deve ser somado a outro capital de giro. Fora do escopo: estudos e
licenciamento, tributos federais e estaduais, custos corporativos, transporte e refino do
concentrado, e infraestrutura externa (estradas, linhas de energia, barragem).
"""

from dataclasses import dataclass

ST_PER_T = 1 / 0.9072  # tonelada curta por tonelada métrica (fator do próprio relatório)
BASE_INDEX_MS_1989 = 911.9  # Marshall & Swift, mineração/beneficiamento, 1989 (Tabela 2, p. 5)
SOURCE = (
    "Camm (1991), U.S. Bureau of Mines IC 9298, Tabelas 23-26; dólares de 1989; "
    "índice M&S 1989 = 911,9 (Tabela 2)"
)


@dataclass(frozen=True)
class CammMillModel:
    id: str
    name: str
    capital_a: float
    capital_b: float
    opex_a: float  # US$/st de alimentação
    opex_b: float
    min_st_d: float
    max_st_d: float


CAMM_MILLS: dict[str, CammMillModel] = {
    m.id: m
    for m in (
        CammMillModel("flot1", "Flotação, 1 produto", 92_600, 0.667, 121, -0.335, 500, 40_000),
        CammMillModel("flot2", "Flotação, 2 produtos", 82_500, 0.702, 149, -0.356, 500, 40_000),
        CammMillModel("flot3", "Flotação, 3 produtos", 83_600, 0.708, 153, -0.344, 500, 40_000),
        CammMillModel("gravity", "Gravimetria", 135_300, 0.529, 67.8, -0.364, 100, 1_000),
    )
}


@dataclass(frozen=True)
class CammEstimate:
    model: str
    capacity_st_d: float
    capital_usd_1989: float
    opex_usd_per_st_1989: float
    capital_usd: float  # atualizado pelo índice informado
    opex_usd_per_st: float
    update_factor: float
    source: str


def camm_mill_estimate(
    model_id: str,
    design_tph: float,
    index_target: float,
    index_base: float = BASE_INDEX_MS_1989,
) -> CammEstimate:
    """Custo da usina completa pela equação do modelo; recusa capacidade fora da faixa do modelo.

    design_tph: alimentação de projeto em t/h métricas (sólidos secos), operando 24 h/dia.
    index_target: índice de custo da data desejada (mesma série do índice-base; o usuário o
    fornece, porque o relatório só cobre até 1990). Atualização: custo × alvo / base (p. 4).
    """
    model = CAMM_MILLS.get(model_id)
    if model is None:
        raise ValueError(f"modelo desconhecido: {model_id}; use um de {sorted(CAMM_MILLS)}")
    if design_tph <= 0 or index_target <= 0 or index_base <= 0:
        raise ValueError("capacidade e índices devem ser positivos")
    x = design_tph * 24 * ST_PER_T
    if not model.min_st_d <= x <= model.max_st_d:
        raise ValueError(
            f"{model.name}: {x:,.0f} st/d fora da faixa de validade "
            f"({model.min_st_d:,.0f} a {model.max_st_d:,.0f} st/d); extrapolação bloqueada"
        )
    factor = index_target / index_base
    cap = model.capital_a * x**model.capital_b
    opex = model.opex_a * x**model.opex_b
    return CammEstimate(model_id, x, cap, opex, cap * factor, opex * factor, factor, SOURCE)
