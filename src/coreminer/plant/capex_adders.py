"""CAPEX além dos equipamentos: civil, elétrica, indiretos, contingência (informados).

Nenhum percentual ou valor é embutido. Três bases: valor fixo, fração do CAPEX de equipamentos,
ou fração do subtotal acumulado (equipamentos + itens anteriores, na ordem informada), que é
como indiretos e contingência costumam ser aplicados.
"""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from coreminer.plant.costs import PriceLevel

AdderBasis = Literal["fixo", "pct_equipamentos", "pct_subtotal"]


class CapexAdder(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    name: str = Field(min_length=1)
    category: Literal["civil", "eletrica", "instrumentacao", "indiretos", "contingencia", "outros"]
    basis: AdderBasis
    amount: float = Field(ge=0)  # moeda ou fração (0 a 1)
    currency: str = Field(min_length=3, max_length=3)
    level: PriceLevel
    source: str = Field(min_length=1)
    base_date: str = Field(pattern=r"^\d{4}-\d{2}(-\d{2})?$")

    @model_validator(mode="after")
    def _fraction_range(self) -> Self:
        if self.basis != "fixo" and self.amount > 1:
            raise ValueError("base percentual é fração (0 a 1), não percentual")
        return self


def apply_adders(equipment_capex: float, adders: list[CapexAdder]) -> list[float]:
    """Valor de cada item, na ordem; 'pct_subtotal' usa equipamentos + itens anteriores."""
    values: list[float] = []
    for a in adders:
        base = {
            "fixo": 1.0,
            "pct_equipamentos": equipment_capex,
            "pct_subtotal": equipment_capex + sum(values),
        }[a.basis]
        values.append(a.amount * base)
    return values
