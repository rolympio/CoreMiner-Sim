"""Estudo integrado: simulação → potência → energia → CAPEX → OPEX de energia."""

from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from coreminer.plant.costs import CapexLine, EquipmentPrice, capex_lines
from coreminer.plant.criteria import DesignCriteria
from coreminer.plant.energy import PlantEnergy, equipment_from_simulation, plant_energy
from coreminer.plant.parametric import CammEstimate, camm_mill_estimate
from coreminer.project import Project, SimulationResult, simulate


class PlantStudyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    project: Project
    criteria: DesignCriteria
    drive_efficiency: float = Field(gt=0, le=1)  # hipótese do usuário (origem D)
    currency: str = Field(min_length=3, max_length=3)
    installation_factor: float = Field(default=0.0, ge=0)
    electricity_price_per_kwh: float | None = Field(default=None, ge=0)
    prices: list[EquipmentPrice] = []
    study_name: str = "Estudo sem nome"
    location: str | None = None  # prioridade sobre a localização do usuário (aba 39)
    # Benchmark paramétrico (Camm, 1991) em USD; as duas entradas vêm juntas.
    benchmark_model: str | None = None
    benchmark_index: float | None = Field(default=None, gt=0)  # M&S da data-alvo, do usuário

    @model_validator(mode="after")
    def _benchmark_inputs_together(self) -> Self:
        if (self.benchmark_model is None) != (self.benchmark_index is None):
            raise ValueError("benchmark: informe o modelo e o índice de custo da data-alvo")
        return self


class PlantStudy(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    request: PlantStudyRequest
    simulation: SimulationResult
    energy: PlantEnergy
    capex: list[CapexLine]
    capex_total: float
    benchmark: CammEstimate | None
    missing_power: list[str]
    missing_prices: list[str]
    energy_cost_annual: float | None
    energy_cost_per_t_feed: float | None
    notes: list[str]


def run_plant_study(req: PlantStudyRequest) -> PlantStudy:
    sim = simulate(req.project)
    equipment, missing_power = equipment_from_simulation(req.project, sim, req.drive_efficiency)
    energy = plant_energy(equipment, req.criteria)
    # uma unidade por equipamento com potência: quantidades vêm do circuito simulado
    lines, missing_prices = capex_lines(
        {e.tag: 1 for e in equipment}, req.prices, req.installation_factor, req.currency
    )
    bench = None
    if req.benchmark_model is not None and req.benchmark_index is not None:
        bench = camm_mill_estimate(
            req.benchmark_model, req.criteria.design_tph, req.benchmark_index
        )
    price = req.electricity_price_per_kwh
    cost = None if price is None else energy.annual_kwh * price
    notes = [
        "Estimativa conceitual; não é orçamento nem cotação.",
        "CAPEX cobre só equipamentos e instalação por fator do usuário; "
        "civil, elétrica, indiretos e contingência não estão incluídos.",
        "OPEX cobre só energia elétrica com preço único; sem demanda, tarifas, pessoal "
        "nem insumos.",
    ]
    if bench is not None:
        notes.append(
            "Benchmark paramétrico (Camm, 1991) em USD, nível 4: usina completa, já com capital "
            "de giro de 2 meses; não somar ao CAPEX por equipamento nem converter sem câmbio."
        )
    if missing_power:
        notes.append("Sem potência publicada pelo modelo: " + ", ".join(missing_power))
    return PlantStudy(
        request=req,
        simulation=sim,
        energy=energy,
        capex=lines,
        capex_total=sum(x.total for x in lines),
        benchmark=bench,
        missing_power=missing_power,
        missing_prices=missing_prices,
        energy_cost_annual=cost,
        energy_cost_per_t_feed=None if cost is None else cost / req.criteria.annual_feed_t,
        notes=notes,
    )
