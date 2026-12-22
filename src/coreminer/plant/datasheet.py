"""Ficha de equipamento: o que o modelo calculou, de onde veio e o que ainda falta confirmar."""

from pydantic import BaseModel, ConfigDict, Field

from coreminer.plant.criteria import DesignCriteria
from coreminer.plant.energy import mill_absorbed_kw

BOND_SOURCE = (
    "Lei de Bond (terceira teoria da cominuição), como implementada em "
    "coreminer.design.energy.bond_specific_energy_kwh_t; referência bibliográfica a completar"
)


class EquipmentDatasheet(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    tag: str = Field(min_length=1)
    kind: str
    function: str
    design_tph_total: float = Field(gt=0)
    unit_capacity_tph: float = Field(gt=0)
    operating_units: int = Field(ge=1)
    standby_units: int = Field(ge=0)
    absorbed_kw_per_unit: float | None = None
    specific_energy_kwh_t: float | None = None
    model_equation: str
    source: str
    limitations: list[str]
    # Nunca inventado: modelos comerciais só entram com catálogo ou cotação consultados.
    commercial_models: list[str] = []
    needs_vendor_confirmation: bool = True


def grinding_mill_sheet(
    tag: str,
    criteria: DesignCriteria,
    wi_kwh_t: float,
    f80_um: float,
    p80_um: float,
    operating_units: int = 1,
    standby_units: int = 0,
) -> EquipmentDatasheet:
    """Ficha de moagem: capacidade de projeto repartida entre as unidades em operação."""
    if operating_units < 1 or standby_units < 0:
        raise ValueError("unidades em operação ≥ 1 e reserva ≥ 0")
    total = criteria.design_tph
    unit = total / operating_units
    power = mill_absorbed_kw(wi_kwh_t, f80_um, p80_um, unit)
    return EquipmentDatasheet(
        tag=tag,
        kind="moinho",
        function=f"redução de F80 {f80_um:g} µm para P80 {p80_um:g} µm",
        design_tph_total=total,
        unit_capacity_tph=unit,
        operating_units=operating_units,
        standby_units=standby_units,
        absorbed_kw_per_unit=power,
        specific_energy_kwh_t=power / unit,
        model_equation="W = 10·Wi·(1/√P80 − 1/√F80) [kWh/t, tamanhos em µm]; P = W · vazão",
        source=BOND_SOURCE,
        limitations=[
            "potência no eixo, sem eficiência de acionamento nem potência instalada",
            "sem correções de eficiência (diâmetro, razão de redução, circuito aberto/fechado)",
            "não dimensiona diâmetro e comprimento do moinho",
            "não prevê a distribuição granulométrica do produto",
        ],
    )
