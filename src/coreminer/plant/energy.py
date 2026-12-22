"""Motor de energia: potência absorvida → elétrica → kWh/ano e kWh/t, por equipamento e por área.

Convenções: potência absorvida = no eixo; elétrica = absorvida / eficiência do acionamento;
instalada = potência nominal do motor (informada, nunca inventada). Demanda simultânea soma só
os equipamentos que operam ao mesmo tempo (o reserva fica de fora). Sem tarifa: preço de
energia depende de dados que o usuário deve fornecer.
"""

from collections import defaultdict
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field

from coreminer.design.energy import bond_specific_energy_kwh_t
from coreminer.design.schema import Sourced
from coreminer.plant.criteria import DesignCriteria
from coreminer.project import Project, SimulationResult


class EquipmentPower(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    tag: str = Field(min_length=1)
    area: str = Field(min_length=1)
    absorbed_kw: Sourced[float]  # no eixo, em operação normal
    drive_efficiency: Sourced[float]  # motor + acionamento, 0–1
    installed_kw: float | None = Field(default=None, gt=0)  # nominal do motor
    standby: bool = False  # reserva: instalado, mas fora da demanda e da energia


@dataclass(frozen=True)
class EquipmentEnergy:
    tag: str
    area: str
    electrical_kw: float
    load_factor: float | None  # absorvida / instalada
    annual_kwh: float
    kwh_per_t_feed: float


@dataclass(frozen=True)
class PlantEnergy:
    items: list[EquipmentEnergy]
    by_area_kwh: dict[str, float]
    installed_kw: float  # só os que informaram potência instalada
    simultaneous_demand_kw: float
    annual_kwh: float
    kwh_per_t_feed: float


def mill_absorbed_kw(wi_kwh_t: float, f80_um: float, p80_um: float, tph: float) -> float:
    """Potência no eixo pela lei de Bond: W (kWh/t) × vazão (t/h). Sem correções de Rowland."""
    return bond_specific_energy_kwh_t(wi_kwh_t, f80_um, p80_um) * tph


def plant_energy(equipment: list[EquipmentPower], criteria: DesignCriteria) -> PlantEnergy:
    hours, feed_t = criteria.effective_hours, criteria.annual_feed_t
    if len({e.tag for e in equipment}) != len(equipment):
        raise ValueError("tags de equipamento duplicadas")
    items: list[EquipmentEnergy] = []
    by_area: defaultdict[str, float] = defaultdict(float)
    installed = 0.0
    for e in equipment:
        eta, p = e.drive_efficiency.value, e.absorbed_kw.value
        if not 0 < eta <= 1 or p < 0:
            raise ValueError(f"{e.tag}: eficiência deve estar em (0, 1] e potência ≥ 0")
        elec = p / eta
        if e.installed_kw is not None:
            if e.installed_kw < p:
                raise ValueError(f"{e.tag}: motor instalado menor que a potência absorvida")
            installed += e.installed_kw
        kwh = 0.0 if e.standby else elec * hours
        by_area[e.area] += kwh
        lf = None if e.installed_kw is None else p / e.installed_kw
        items.append(EquipmentEnergy(e.tag, e.area, elec, lf, kwh, kwh / feed_t))
    total = sum(by_area.values())
    demand = sum(i.electrical_kw for i, e in zip(items, equipment, strict=True) if not e.standby)
    return PlantEnergy(items, dict(by_area), installed, demand, total, total / feed_t)


# Indicadores de potência que os equipamentos já publicam, em ordem de preferência. Nenhum é
# potência de motor: são potências do modelo (eixo, líquida ou de Bond).
_POWER_KEYS = (
    "Potência no eixo (kW)",
    "Potência (kW)",
    "Potência líquida Austin (kW)",
    "Potência de Bond (kW)",
    "Potência estimada (kW)",
)


def equipment_from_simulation(
    project: Project, result: SimulationResult, drive_efficiency: float
) -> tuple[list[EquipmentPower], list[str]]:
    """Potências do circuito simulado e as tags sem potência publicada (a informar).

    Potência líquida do modelo (ex.: "Potência (kW)" do Herbst-Fuerstenau) é tratada como
    absorvida no eixo, sem perdas mecânicas. A eficiência é única e vem do chamador (origem D).
    A área é o tipo do equipamento até o primeiro ponto. Potência instalada não é inferida.
    """
    found: list[EquipmentPower] = []
    missing: list[str] = []
    for spec in project.units:
        shown = result.unit_indicators.get(spec.id, {})
        key = next((k for k in _POWER_KEYS if k in shown), None)
        if key is None:
            missing.append(spec.id)
            continue
        found.append(
            EquipmentPower(
                tag=spec.id,
                area=spec.type.split(".")[0],
                absorbed_kw=Sourced(value=shown[key], origin="C"),
                drive_efficiency=Sourced(value=drive_efficiency, origin="D"),
            )
        )
    return found, missing
