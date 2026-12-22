"""OPEX de insumos, manutenção, água e outros: itens informados pelo usuário, sem valores embutidos.

Três bases: por tonelada alimentada, valor fixo anual, ou fração anual do CAPEX de equipamentos
(manutenção). Cada item traz nível de preço, fonte e data-base.
"""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from coreminer.plant.costs import PriceLevel

OpexBasis = Literal["por_t_alimentada", "por_ano", "pct_capex_ano"]


class OpexItem(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    name: str = Field(min_length=1)
    category: Literal["reagente", "consumivel", "manutencao", "agua", "outros"]
    basis: OpexBasis
    amount: float = Field(ge=0)  # moeda/t, moeda/ano ou fração do CAPEX por ano
    currency: str = Field(min_length=3, max_length=3)
    level: PriceLevel
    source: str = Field(min_length=1)
    base_date: str = Field(pattern=r"^\d{4}-\d{2}(-\d{2})?$")

    @model_validator(mode="after")
    def _fraction_range(self) -> Self:
        if self.basis == "pct_capex_ano" and self.amount > 1:
            raise ValueError("pct_capex_ano é fração do CAPEX (0 a 1), não percentual")
        return self

    def annual_cost(self, annual_feed_t: float, capex_total: float) -> float:
        base = {"por_t_alimentada": annual_feed_t, "por_ano": 1.0, "pct_capex_ano": capex_total}
        return self.amount * base[self.basis]
