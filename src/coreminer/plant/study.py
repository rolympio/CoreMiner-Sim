"""Estudo integrado: simulação → potência → energia → CAPEX → OPEX de energia."""

from typing import Any, Self

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

from coreminer.design.schema import Sourced
from coreminer.plant.capex_adders import CapexAdder, apply_adders
from coreminer.plant.costs import CapexLine, EquipmentPrice, capex_lines
from coreminer.plant.criteria import DesignCriteria
from coreminer.plant.datasheet import EquipmentDatasheet, bond_sheet, process_sheet
from coreminer.plant.energy import (
    EquipmentPower,
    PlantEnergy,
    equipment_from_simulation,
    mill_absorbed_kw,
    plant_energy,
)
from coreminer.plant.opex import OpexItem
from coreminer.plant.parametric import CammEstimate, camm_mill_estimate
from coreminer.plant.personnel import Position
from coreminer.plant.profile import RegionalProfile, apply_profile
from coreminer.plant.tariff import EnergyTariff, annual_energy_cost
from coreminer.plant.uncertainty import CapexUncertainty
from coreminer.project import Project, SimulationResult, _solve_with_units, simulate
from coreminer.solver.circuit import Port


class PlantStudyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    project: Project
    criteria: DesignCriteria
    drive_efficiency: float = Field(gt=0, le=1)  # hipótese do usuário (origem D)
    currency: str = Field(min_length=3, max_length=3)
    installation_factor: float = Field(default=0.0, ge=0)
    electricity_price_per_kwh: float | None = Field(default=None, ge=0)
    tariff: EnergyTariff | None = None  # alternativa ao preço único
    prices: list[EquipmentPrice] = []
    personnel: list[Position] = []
    opex_items: list[OpexItem] = []
    capex_adders: list[CapexAdder] = []
    capex_uncertainty: CapexUncertainty | None = None
    profile: RegionalProfile | None = None  # padrões locais; o que a requisição informa vale
    study_name: str = "Estudo sem nome"
    location: str | None = None  # prioridade sobre a localização do usuário (aba 39)
    # Benchmark paramétrico (Camm, 1991) em USD; as duas entradas vêm juntas.
    # Wi de Bond (kWh/t) por tag de cominuição: dá potência e ficha onde o modelo não publica.
    bond_wi_kwh_t: dict[str, float] = {}
    benchmark_model: str | None = None
    benchmark_index: float | None = Field(default=None, gt=0)  # M&S da data-alvo, do usuário

    @model_validator(mode="before")
    @classmethod
    def _merge_profile(cls, data: Any) -> Any:
        if isinstance(data, dict) and data.get("profile") is not None:
            prof = RegionalProfile.model_validate(data["profile"])
            return apply_profile(prof, data) | {"profile": prof}
        return data

    @model_validator(mode="after")
    def _benchmark_inputs_together(self) -> Self:
        if self.tariff is not None and self.electricity_price_per_kwh is not None:
            raise ValueError("informe tarifa OU preço único de energia, não os dois")
        if self.tariff is not None and self.tariff.currency != self.currency:
            raise ValueError("moeda da tarifa difere da moeda do estudo; informe o câmbio")
        item_currencies = [
            *(x.currency for x in self.opex_items),
            *(a.currency for a in self.capex_adders),
        ]
        if any(c != self.currency for c in item_currencies):
            raise ValueError("moeda de item de OPEX ou CAPEX difere da do estudo; informe o câmbio")
        if any(p.currency != self.currency for p in self.personnel):
            raise ValueError("moeda do pessoal difere da moeda do estudo; informe o câmbio")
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
    capex_adders_total: float
    capex_grand_total: float
    capex_range: tuple[float, float] | None
    benchmark: CammEstimate | None
    sheets: list[EquipmentDatasheet]
    missing_power: list[str]
    missing_prices: list[str]
    energy_cost_annual: float | None
    energy_cost_per_t_feed: float | None
    personnel_cost_annual: float
    personnel_cost_per_t_feed: float
    opex_items_annual: float
    opex_items_per_t_feed: float
    notes: list[str]


def run_plant_study(req: PlantStudyRequest) -> PlantStudy:
    sim = simulate(req.project)
    equipment, missing_power = equipment_from_simulation(req.project, sim, req.drive_efficiency)
    sheets, extra, bond_notes = _bond_equipment(req)
    sheets += _process_sheets(req, {s.tag for s in sheets}, equipment + extra)
    published = {e.tag for e in equipment}
    equipment += [e for e in extra if e.tag not in published]
    missing_power = [t for t in missing_power if t not in {e.tag for e in extra}]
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
    if req.tariff is not None:
        cost = annual_energy_cost(req.tariff, energy.annual_kwh, energy.simultaneous_demand_kw)
    notes = [
        "Estimativa conceitual; não é orçamento nem cotação.",
        "CAPEX = equipamentos com instalação por fator do usuário, mais os itens adicionais "
        "informados (civil, elétrica, indiretos, contingência); o que não foi informado "
        "não está incluído.",
        "OPEX cobre só energia, pessoal e os itens informados pelo usuário; o que não foi "
        "informado (reagentes, consumíveis, manutenção, água) não está incluído.",
    ]
    personnel_cost = sum(p.annual_cost for p in req.personnel)
    feed_t = req.criteria.annual_feed_t
    capex_total = sum(x.total for x in lines)
    adders_total = sum(apply_adders(capex_total, req.capex_adders))
    items_cost = sum(x.annual_cost(feed_t, capex_total) for x in req.opex_items)
    simulated_feed = float(sum(np.sum(f.solids_tph) for f in req.project.feeds))
    nominal = req.criteria.nominal_tph.value
    if simulated_feed > 0 and abs(simulated_feed - nominal) > 0.01 * nominal:
        notes.append(
            f"ATENÇÃO: vazão nominal ({nominal:g} t/h) difere da alimentação simulada "
            f"({simulated_feed:g} t/h). Energia e CAPEX vêm do circuito simulado; kWh/t e "
            "OPEX por tonelada usam a vazão nominal: ajuste um dos dois."
        )
    if req.profile is not None:
        notes.append(
            f"Perfil regional: {req.profile.name}. Pendências do perfil: "
            + ("; ".join(req.profile.pending) or "nenhuma informada")
        )
    if bench is not None:
        notes.append(
            "Benchmark paramétrico (Camm, 1991) em USD, nível 4: usina completa, já com capital "
            "de giro de 2 meses; não somar ao CAPEX por equipamento nem converter sem câmbio."
        )
    notes += bond_notes
    if missing_power:
        notes.append("Sem potência publicada pelo modelo: " + ", ".join(missing_power))
    return PlantStudy(
        request=req,
        simulation=sim,
        energy=energy,
        capex=lines,
        capex_total=capex_total,
        capex_adders_total=adders_total,
        capex_grand_total=capex_total + adders_total,
        capex_range=(
            None
            if req.capex_uncertainty is None
            else req.capex_uncertainty.bounds(capex_total + adders_total)
        ),
        benchmark=bench,
        sheets=sheets,
        missing_power=missing_power,
        missing_prices=missing_prices,
        energy_cost_annual=cost,
        energy_cost_per_t_feed=None if cost is None else cost / req.criteria.annual_feed_t,
        personnel_cost_annual=personnel_cost,
        personnel_cost_per_t_feed=personnel_cost / feed_t,
        opex_items_annual=items_cost,
        opex_items_per_t_feed=items_cost / feed_t,
        notes=notes,
    )


def _bond_equipment(
    req: PlantStudyRequest,
) -> tuple[list[EquipmentDatasheet], list[EquipmentPower], list[str]]:
    """Ficha e potência de Bond para os tags com Wi informado, usando F80/P80 simulados."""
    if not req.bond_wi_kwh_t:
        return [], [], []
    _, _, units, result = _solve_with_units(req.project)
    types = {u.id: u.type for u in req.project.units}
    sheets: list[EquipmentDatasheet] = []
    powers: list[EquipmentPower] = []
    notes: list[str] = []
    for tag, wi in req.bond_wi_kwh_t.items():
        if tag not in units:
            raise ValueError(f"Wi de Bond para tag inexistente: {tag}")
        feed = result.unit_inputs[tag].get("feed")
        out = result.streams.get(Port(tag, units[tag].outputs[0]))
        f80 = None if feed is None else feed.grid.size_at_passing(feed.solids_by_size_tph, 0.8)
        p80 = None if out is None else out.grid.size_at_passing(out.solids_by_size_tph, 0.8)
        if feed is None or f80 is None or p80 is None:
            raise ValueError(f"{tag}: sem F80/P80 simulados para aplicar Bond")
        sheet = bond_sheet(tag, feed.solids_total_tph, wi, f80, p80)
        sheets.append(sheet)
        if sheet.absorbed_kw_per_unit is not None:
            kw = mill_absorbed_kw(wi, f80, p80, feed.solids_total_tph)
            powers.append(
                EquipmentPower(
                    tag=tag,
                    area=types[tag].split(".")[0],
                    absorbed_kw=Sourced(value=kw, origin="C"),
                    drive_efficiency=Sourced(value=req.drive_efficiency, origin="D"),
                )
            )
        notes.append(
            f"{tag}: potência por Bond (Wi {wi:g} kWh/t, informado) sobre a vazão simulada"
        )
    return sheets, powers, notes


def _process_sheets(
    req: PlantStudyRequest, done: set[str], powered: list[EquipmentPower]
) -> list[EquipmentDatasheet]:
    """Fichas de processo para os equipamentos que ainda não têm ficha de dimensionamento."""
    _, _, _, result = _solve_with_units(req.project)
    kw = {e.tag: e.absorbed_kw.value for e in powered}
    out: list[EquipmentDatasheet] = []
    for spec in req.project.units:
        feeds = result.unit_inputs.get(spec.id, {}).values()
        solids = sum(f.solids_total_tph for f in feeds)
        if spec.id in done or solids <= 0:
            continue
        water = sum(f.water_tph for f in feeds)
        out.append(
            process_sheet(
                spec.id, spec.type, solids, water, req.criteria.design_factor, kw.get(spec.id)
            )
        )
    return out
