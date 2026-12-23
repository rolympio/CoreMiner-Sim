"""Itens de custo com hierarquia de confiabilidade. Nenhum preço é embutido: vêm do usuário
ou de uma fonte pública registrada, sempre com origem, moeda e data-base."""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

# 1 é o mais confiável; 6 é hipótese de engenharia.
PriceLevel = Literal[
    "1-cotacao",
    "2-preco-publico",
    "3-historico-indexado",
    "4-parametrico",
    "5-benchmark",
    "6-hipotese",
]


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class EquipmentPrice(_M):
    """Preço de aquisição de UMA unidade, identificado pela tag do equipamento."""

    tag: str = Field(min_length=1)
    unit_price: float = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)
    base_date: str = Field(pattern=r"^\d{4}-\d{2}(-\d{2})?$")  # AAAA-MM[-DD]
    level: PriceLevel
    source: str = Field(min_length=1)
    url: str | None = None
    condition: Literal["novo", "usado"] = "novo"
    used_justification: str | None = None

    @model_validator(mode="after")
    def _used_needs_reason(self) -> Self:
        if self.condition == "usado" and not self.used_justification:
            raise ValueError(
                f"{self.tag}: preço de equipamento usado só vale como referência com justificativa"
            )
        return self


class CapexLine(_M):
    item_id: str  # CX-<tag>: identificador estável do item de custo
    tag: str
    quantity: int
    unit_price: float
    purchase: float
    installation: float
    total: float
    currency: str
    level: PriceLevel
    source: str


def capex_lines(
    quantities: dict[str, int],
    prices: list[EquipmentPrice],
    installation_factor: float,
    currency: str,
) -> tuple[list[CapexLine], list[str]]:
    """CAPEX direto de equipamentos: aquisição × (1 + fator de instalação).

    O fator é do usuário (hipótese explícita) e cobre só montagem; frete, civil, elétrica e
    indiretos não estão incluídos. Preços em outra moeda são recusados: sem câmbio, não
    há conversão. Devolve também as tags sem preço (precisam de cotação).
    """
    if installation_factor < 0:
        raise ValueError("fator de instalação não pode ser negativo")
    by_tag = {p.tag: p for p in prices}
    if len(by_tag) != len(prices):
        raise ValueError("preços duplicados para a mesma tag")
    lines: list[CapexLine] = []
    missing: list[str] = []
    for tag, qty in quantities.items():
        p = by_tag.get(tag)
        if p is None:
            missing.append(tag)
            continue
        if p.currency != currency:
            raise ValueError(f"{tag}: moeda {p.currency} difere de {currency}; informe o câmbio")
        buy = p.unit_price * qty
        inst = buy * installation_factor
        lines.append(
            CapexLine(
                item_id=f"CX-{tag}",
                tag=tag,
                quantity=qty,
                unit_price=p.unit_price,
                purchase=buy,
                installation=inst,
                total=buy + inst,
                currency=currency,
                level=p.level,
                source=p.source,
            )
        )
    return lines, missing
