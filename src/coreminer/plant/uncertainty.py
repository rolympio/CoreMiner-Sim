"""Classe de estimativa (AACE) e faixa de incerteza do CAPEX, informadas pelo usuário.

As faixas de precisão de cada classe não são embutidas: o usuário informa os limites inferior e
superior (frações sobre o valor estimado) com a fonte que adotou.
"""

from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class CapexUncertainty(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    aace_class: Literal[1, 2, 3, 4, 5]
    low_fraction: float = Field(le=0, gt=-1)  # ex.: -0,2 para −20 %
    high_fraction: float = Field(ge=0)
    source: str = Field(min_length=1)

    @model_validator(mode="after")
    def _not_degenerate(self) -> Self:
        if self.low_fraction == 0 and self.high_fraction == 0:
            raise ValueError("faixa de incerteza nula; informe limites inferior e superior")
        return self

    def bounds(self, estimate: float) -> tuple[float, float]:
        return estimate * (1 + self.low_fraction), estimate * (1 + self.high_fraction)
