"""Tarifa de energia elétrica configurável (ponta, fora de ponta, demanda e tributos).

Nenhum valor é embutido: preços e tributos vêm do contrato ou da resolução da distribuidora e
são informados com fonte e data-base. Tributos entram "por dentro": custo / (1 − alíquota).
"""

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class EnergyTariff(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    currency: str = Field(min_length=3, max_length=3)
    energy_peak_per_kwh: float = Field(ge=0)
    energy_offpeak_per_kwh: float = Field(ge=0)
    demand_peak_per_kw_month: float = Field(ge=0)
    demand_offpeak_per_kw_month: float = Field(ge=0)
    peak_share_of_energy: float = Field(ge=0, le=1)  # fração dos kWh consumidos na ponta
    tax_rate: float = Field(default=0.0, ge=0, lt=1)  # carga sobre o valor final
    contracted_demand_peak_kw: float | None = Field(default=None, gt=0)
    contracted_demand_offpeak_kw: float | None = Field(default=None, gt=0)
    source: str = Field(min_length=1)  # ex.: resolução, contrato, fatura
    base_date: str = Field(pattern=r"^\d{4}-\d{2}(-\d{2})?$")

    @model_validator(mode="after")
    def _demand_both_or_none(self) -> Self:
        if (self.contracted_demand_peak_kw is None) != (self.contracted_demand_offpeak_kw is None):
            raise ValueError("demanda contratada: informe ponta e fora de ponta, ou nenhuma")
        return self


def annual_energy_cost(
    tariff: EnergyTariff, annual_kwh: float, simultaneous_demand_kw: float
) -> float:
    """Custo anual: energia por posto horário + demanda (12 meses), com tributos por dentro.

    Sem demanda contratada informada, usa a demanda simultânea calculada nos dois postos.
    """
    if annual_kwh < 0 or simultaneous_demand_kw < 0:
        raise ValueError("energia e demanda não podem ser negativas")
    share = tariff.peak_share_of_energy
    energy = annual_kwh * (
        share * tariff.energy_peak_per_kwh + (1 - share) * tariff.energy_offpeak_per_kwh
    )
    peak_kw = tariff.contracted_demand_peak_kw or simultaneous_demand_kw
    off_kw = tariff.contracted_demand_offpeak_kw or simultaneous_demand_kw
    demand = 12 * (
        peak_kw * tariff.demand_peak_per_kw_month + off_kw * tariff.demand_offpeak_per_kw_month
    )
    return (energy + demand) / (1 - tariff.tax_rate)
