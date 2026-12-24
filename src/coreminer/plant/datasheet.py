"""Ficha de equipamento: o que o modelo calculou, de onde veio e o que ainda falta confirmar."""

from pydantic import BaseModel, ConfigDict, Field

from coreminer.design.cyclone import size_cyclone_battery
from coreminer.plant.criteria import DesignCriteria
from coreminer.plant.energy import mill_absorbed_kw
from coreminer.stream import Stream

BOND_SOURCE = (
    "Lei de Bond (terceira teoria da cominuição), como implementada em "
    "coreminer.design.energy.bond_specific_energy_kwh_t. BOND, F. C. The Third Theory of "
    "Comminution. Transactions AIME, v. 193, p. 484-494, 1952 (referência informada pelo usuário)"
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


def bond_sheet(
    tag: str,
    total_tph: float,
    wi_kwh_t: float,
    f80_um: float,
    p80_um: float,
    kind: str = "moinho",
    operating_units: int = 1,
    standby_units: int = 0,
) -> EquipmentDatasheet:
    """Ficha de cominuição pela lei de Bond para a vazão total dada, repartida entre unidades."""
    if operating_units < 1 or standby_units < 0:
        raise ValueError("unidades em operação ≥ 1 e reserva ≥ 0")
    unit = total_tph / operating_units
    power = mill_absorbed_kw(wi_kwh_t, f80_um, p80_um, unit)
    return EquipmentDatasheet(
        tag=tag,
        kind=kind,
        function=f"redução de F80 {f80_um:g} µm para P80 {p80_um:g} µm",
        design_tph_total=total_tph,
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
    return bond_sheet(
        tag, criteria.design_tph, wi_kwh_t, f80_um, p80_um, "moinho", operating_units, standby_units
    )


CRUSHER_LIMITS = [
    "potência no eixo pela lei de Bond com o índice de trabalho de britagem informado",
    "não dimensiona abertura, câmara nem modelo; não prevê a granulometria do produto",
    "sem correção de eficiência, de umidade nem de alimentação (escalpo)",
]


def crusher_sheet(
    tag: str,
    criteria: DesignCriteria,
    wi_crushing_kwh_t: float,
    f80_um: float,
    p80_um: float,
    kind: str = "britador",
    operating_units: int = 1,
    standby_units: int = 0,
) -> EquipmentDatasheet:
    """Ficha de britador: mesma energia de Bond do moinho, com índice de britagem do usuário."""
    sheet = grinding_mill_sheet(
        tag, criteria, wi_crushing_kwh_t, f80_um, p80_um, operating_units, standby_units
    )
    return sheet.model_copy(
        update={"kind": kind, "function": f"britagem de F80 {f80_um:g} µm a P80 {p80_um:g} µm",
                "limitations": CRUSHER_LIMITS}
    )  # fmt: skip


def cyclone_battery_sheet(
    tag: str, feed: Stream, target_d50c_um: float, design_tph: float | None = None
) -> EquipmentDatasheet:
    """Ficha da bateria de hidrociclones pelas correlações de Plitt (via coreminer.design.cyclone).

    A bateria é dimensionada para a alimentação dada; design_tph só rotula a capacidade.
    """
    d = size_cyclone_battery(feed, target_d50c_um)
    total = design_tph or feed.solids_total_tph
    return EquipmentDatasheet(
        tag=tag,
        kind="bateria de hidrociclones",
        function=f"classificação com d50c alvo de {target_d50c_um:g} µm",
        design_tph_total=total,
        unit_capacity_tph=total / d.n_units,
        operating_units=d.n_units,
        standby_units=d.n_spare,
        model_equation=(
            f"Plitt: {d.n_units} ciclones de Dc = {d.params.cyclone_cm:.1f} cm; "
            f"ΔP = {d.pressure_kpa:.1f} kPa; d50c = {d.d50c_um:.1f} µm"
        ),
        source="Correlações empíricas de Plitt, como implementadas em coreminer.equipments."
        "cyclones.PlittCyclone. PLITT, L. R. A Mathematical Model of the Hydrocyclone Classifier. "
        "CIM Bulletin, v. 69, n. 776, p. 114-123, 1976 (referência informada pelo usuário)",
        limitations=[
            *d.warnings,
            "não prevê eficiência de partição completa nem roping",
            "dimensões de entrada, vórtice e ápice seguem proporções de hipótese (origem D)",
        ],
    )


def process_sheet(
    tag: str,
    equipment_type: str,
    feed_solids_tph: float,
    feed_water_tph: float,
    design_factor: float,
    published_kw: float | None,
) -> EquipmentDatasheet:
    """Ficha para equipamento sem modelo de dimensionamento: só o que a simulação calculou.

    Capacidade = vazão de sólidos simulada × fator de projeto. Não inventa diâmetro, área,
    número de unidades nem modelo comercial: tudo isso fica para catálogo ou cotação.
    """
    return EquipmentDatasheet(
        tag=tag,
        kind=equipment_type,
        function=f"operação do modelo {equipment_type}; água na alim. {feed_water_tph:.1f} t/h",
        design_tph_total=feed_solids_tph * design_factor,
        unit_capacity_tph=feed_solids_tph * design_factor,
        operating_units=1,
        standby_units=0,
        absorbed_kw_per_unit=published_kw,
        model_equation="resultado do modelo no simulador (sem dimensionamento físico)",
        source=f"simulação CoreMiner-Sim, tipo {equipment_type}",
        limitations=[
            "dimensões, número de unidades e reserva não dimensionados: exigem critério de "
            "projeto e catálogo do fabricante",
            "capacidade = vazão simulada × fator de projeto, sem margem de equipamento",
            "potência só aparece se o modelo a publica",
        ],
    )
