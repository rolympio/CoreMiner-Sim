"""Critérios de projeto: separa produção nominal, efetiva, capacidade de projeto e instalada.

Cada fator entra em UM só lugar, para não aplicar disponibilidade, utilização ou fator de
projeto duas vezes:
- disponibilidade e utilização só reduzem as horas efetivas (produção);
- o fator de projeto só aumenta a capacidade de projeto (dimensionamento), nunca a produção.
"""

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from coreminer.design.schema import Sourced


class DesignCriteria(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    nominal_tph: Sourced[float]  # sólidos secos, com a planta operando
    operating_days: float = Field(default=365, gt=0, le=366)
    hours_per_day: float = Field(default=24, gt=0, le=24)
    availability: float | None = Field(default=None, gt=0, le=1)  # física
    utilization: float | None = Field(default=None, gt=0, le=1)  # operacional
    # Alternativa a availability+utilization quando o estudo já fixa as horas efetivas.
    effective_hours_per_year: float | None = Field(default=None, gt=0, le=8784)
    design_factor: float = Field(default=1.0, ge=1.0, le=2.0)  # só capacidade de projeto
    peak_factor: float | None = Field(default=None, ge=1.0, le=3.0)  # sobre a nominal

    @model_validator(mode="after")
    def _one_way_to_effective_hours(self) -> Self:
        by_factors = self.availability is not None or self.utilization is not None
        if by_factors and self.effective_hours_per_year is not None:
            raise ValueError(
                "informe disponibilidade/utilização OU horas efetivas, não os dois "
                "(evita aplicar a perda de tempo duas vezes)"
            )
        if not by_factors and self.effective_hours_per_year is None:
            raise ValueError("informe disponibilidade e utilização, ou as horas efetivas")
        if by_factors and (self.availability is None or self.utilization is None):
            raise ValueError("disponibilidade e utilização devem ser informadas juntas")
        if (
            self.effective_hours_per_year is not None
            and self.effective_hours_per_year > self.scheduled_hours
        ):
            raise ValueError("horas efetivas excedem as horas programadas")
        return self

    @property
    def scheduled_hours(self) -> float:
        return self.operating_days * self.hours_per_day

    @property
    def effective_hours(self) -> float:
        if self.effective_hours_per_year is not None:
            return self.effective_hours_per_year
        # o validador garante que ambos existem quando não há horas efetivas
        return self.scheduled_hours * (self.availability or 0) * (self.utilization or 0)

    @property
    def annual_feed_t(self) -> float:
        """Produção efetiva: alimentação anual (sem fator de projeto)."""
        return self.nominal_tph.value * self.effective_hours

    @property
    def design_tph(self) -> float:
        """Capacidade de projeto: base do dimensionamento dos equipamentos."""
        return self.nominal_tph.value * self.design_factor

    @property
    def peak_tph(self) -> float | None:
        return None if self.peak_factor is None else self.nominal_tph.value * self.peak_factor
