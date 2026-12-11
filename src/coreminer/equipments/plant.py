"""HPGR, moinho vertical, separador magnético e blocos em paralelo."""

from collections.abc import Mapping
from typing import Any, ClassVar

import numpy as np
from pydantic import Field, create_model

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.equipments.cyclones import PartitionCyclone, PlittCyclone
from coreminer.equipments.iron_ore import (
    Crusher,
    CrusherParams,
    FlotationBank,
    Fraction,
    GravitySeparator,
    VibratingScreen,
    _unit,
)
from coreminer.equipments.separation import SpeciesSplit
from coreminer.stream import Stream


class HpgrParams(CrusherParams):
    edge_fraction: Fraction = _unit("Fração que passa pelas bordas (britagem fraca)", "-")
    edge_size_factor: float = _unit("Quantas vezes K1 e K2 são maiores nas bordas", "-", ge=1)
    roll_diameter_m: float = _unit("Diâmetro dos rolos", "m", gt=0)
    roll_width_m: float = _unit("Largura dos rolos", "m", gt=0)
    gap_mm: float = _unit("Abertura operacional", "mm", gt=0)
    roll_speed_m_s: float = _unit("Velocidade periférica", "m/s", gt=0)
    flake_density_t_m3: float = _unit("Densidade da placa (flake)", "t/m³", gt=0)
    specific_energy_kwh_t: float = _unit("Energia específica medida ou de projeto", "kWh/t", gt=0)


class Hpgr(Equipment[HpgrParams]):
    """Zona de compressão e bordas, cada uma como um britador de Whiten.

    A energia específica não altera a granulometria: K1, K2 e a quebra devem
    corresponder a essa energia (ensaio ou ajuste).
    """

    type_id = "comminution.hpgr"
    version = "1"
    name = "Prensa de rolos (HPGR)"
    inputs = ("feed",)
    outputs = ("product",)
    Params = HpgrParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "k1_um": 500,
            "k2_um": 8000,
            "k3": 2.3,
            "phi": 0.35,
            "gamma": 0.7,
            "beta": 3,
            "edge_fraction": 0.15,
            "edge_size_factor": 4,
            "roll_diameter_m": 1.7,
            "roll_width_m": 1.4,
            "gap_mm": 35,
            "roll_speed_m_s": 1.5,
            "flake_density_t_m3": 2.8,
            "specific_energy_kwh_t": 2.0,
        }

    def _crushed(self, feed: Stream, size_factor: float) -> np.ndarray:
        p = self.params
        fields = {name: getattr(p, name) for name in CrusherParams.model_fields}
        fields["k1_um"] *= size_factor
        fields["k2_um"] *= size_factor
        return Crusher(CrusherParams(**fields)).calculate({"feed": feed})["product"].solids_tph

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        solids = (1 - p.edge_fraction) * self._crushed(feed, 1) + p.edge_fraction * self._crushed(
            feed, p.edge_size_factor
        )
        return {"product": Stream(feed.grid, feed.species, solids, feed.water_tph)}

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        p, tph = self.params, inputs["feed"].solids_total_tph
        capacity = 3600 * p.roll_width_m * p.gap_mm / 1000 * p.roll_speed_m_s * p.flake_density_t_m3
        return {
            "Capacidade (t/h)": capacity,
            "Utilização da capacidade (%)": 100 * tph / capacity,
            "Potência (kW)": p.specific_energy_kwh_t * tph,
            "Vazão específica ṁ (t·s/m³h)": capacity
            / (p.roll_diameter_m * p.roll_width_m * p.roll_speed_m_s),
        }


class VerticalMillParams(EquipmentParams):
    power_kw: float = _unit("Potência líquida no eixo", "kW", gt=0)
    work_index_kwh_t: float = _unit("Índice de trabalho de Bond", "kWh/t", gt=0)
    energy_factor: float = _unit(
        "Energia necessária em relação ao moinho de bolas (1 = Bond puro)", "-", gt=0
    )
    uniformity: float = _unit("Índice de uniformidade do produto (Rosin-Rammler)", "-", gt=0)


class VerticalMill(Equipment[VerticalMillParams]):
    """P80 pela equação de Bond: E = f · 10 Wi (1/√P80 − 1/√F80).

    O produto segue Rosin-Rammler com esse P80, sem nunca ficar mais grosso que a
    alimentação.
    """

    type_id = "grinding.vertical_mill"
    version = "1"
    name = "Moinho vertical"
    inputs = ("feed",)
    outputs = ("product",)
    Params = VerticalMillParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"power_kw": 1000, "work_index_kwh_t": 12, "energy_factor": 0.7, "uniformity": 1.2}

    def _p80(self, feed: Stream) -> tuple[float, float]:
        p, tph = self.params, feed.solids_total_tph
        f80 = feed.grid.size_at_passing(feed.solids_by_size_tph, 0.8)
        if f80 is None:
            raise ValueError("F80 fora da malha: acrescente peneiras para cobrir a alimentação")
        inverse = 1 / np.sqrt(f80) + p.power_kw / tph / (p.energy_factor * 10 * p.work_index_kwh_t)
        return f80, float(inverse**-2)

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return {"product": feed}
        _, p80 = self._p80(feed)
        grid, p = feed.grid, self.params
        d63 = p80 / np.log(5) ** (1 / p.uniformity)  # 80% passante em p80
        target = 1 - np.exp(-((np.array(grid.apertures_um) / d63) ** p.uniformity))
        original = grid.cumulative_passing(feed.solids_by_size_tph)
        passing = np.maximum(target, original)
        fractions = -np.diff(np.concatenate(([1.0], passing, [0.0])))
        solids = np.outer(np.clip(fractions, 0, None), feed.solids_by_species_tph)
        return {"product": Stream(grid, feed.species, solids, feed.water_tph)}

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return {}
        f80, p80 = self._p80(feed)
        out = self._calculate(inputs)["product"]
        actual_p80 = out.grid.size_at_passing(out.solids_by_size_tph, 0.8)
        result: dict[str, float] = {
            "F80 (µm)": f80,
            "P80 de Bond (µm)": p80,
            "Energia específica (kWh/t)": self.params.power_kw / feed.solids_total_tph,
        }
        if actual_p80 is not None:
            result["P80 real (µm)"] = actual_p80
        return result

    def warnings(self, inputs: Mapping[str, Stream]) -> list[str]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return []
        _, bond_p80 = self._p80(feed)
        out = self._calculate(inputs)["product"]
        actual_p80 = out.grid.size_at_passing(out.solids_by_size_tph, 0.8)
        if actual_p80 is not None and abs(actual_p80 - bond_p80) / bond_p80 > 0.05:
            return [
                f"P80 real ({actual_p80:.1f} µm) diverge mais de 5% do P80 de Bond "
                f"({bond_p80:.1f} µm): a malha ou os finos da alimentação limitaram o recorte"
            ]
        return []


class MagneticSeparator(SpeciesSplit):
    """Recuperação declarada por espécie (LIMS, WHIMS, tambor): não prevê campo."""

    type_id = "concentration.magnetic"
    name = "Separador magnético"

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"recovery_to_concentrate": [0.9, 0.08], "water_to_concentrate": 0.3}


class FlotationCell(FlotationBank):
    type_id = "concentration.flotation_cell"
    name = "Célula de flotação"

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {**FlotationBank.example_params(n_classes), "cells": 1}


class Parallel(Equipment[Any]):
    """N unidades iguais: a alimentação é dividida por N e as saídas somadas."""

    model: ClassVar[type[Equipment[Any]]]

    def _one(self, inputs: Mapping[str, Stream]) -> tuple[Equipment[Any], dict[str, Stream]]:
        n = self.params.units_in_parallel
        shared = {k: getattr(self.params, k) for k in self.model.Params.model_fields}
        part = {
            port: Stream(s.grid, s.species, s.solids_tph / n, s.water_tph / n)
            for port, s in inputs.items()
        }
        return self.model(self.model.Params(**shared)), part

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        unit, part = self._one(inputs)
        n = self.params.units_in_parallel
        return {
            port: Stream(s.grid, s.species, s.solids_tph * n, s.water_tph * n)
            for port, s in unit.calculate(part).items()
        }

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        unit, part = self._one(inputs)
        feed = part[unit.inputs[0]]
        volume = feed.water_tph + sum(
            m / s.density_t_m3
            for m, s in zip(feed.solids_by_species_tph, feed.species, strict=True)
        )
        return {
            "Sólidos por unidade (t/h)": feed.solids_total_tph,
            "Polpa por unidade (m³/h)": float(volume),
            **unit.indicators(part),
        }

    def warnings(self, inputs: Mapping[str, Stream]) -> list[str]:
        unit, part = self._one(inputs)
        return unit.warnings(part)


def parallel(model: type[Equipment[Any]], type_id: str, name: str, count: int) -> type[Parallel]:
    params = create_model(
        f"{model.Params.__name__}Parallel",
        __base__=model.Params,
        units_in_parallel=(
            int,
            Field(
                ge=1,
                le=1000,
                description="Número de unidades iguais em paralelo",
                json_schema_extra={"unit": "-"},
            ),
        ),
    )

    def example_params(cls: type[Parallel], n_classes: int) -> dict[str, Any]:
        return {**model.example_params(n_classes), "units_in_parallel": count}

    return type(
        f"{model.__name__}Parallel",
        (Parallel,),
        {
            "model": model,
            "type_id": type_id,
            "version": model.version,
            "name": name,
            "inputs": model.inputs,
            "outputs": model.outputs,
            "Params": params,
            "example_params": classmethod(example_params),
        },
    )


CycloneBattery = parallel(
    PlittCyclone, "classification.cyclone_battery", "Bateria de hidrociclones (Plitt)", 6
)
PartitionCycloneBattery = parallel(
    PartitionCyclone, "classification.partition_battery", "Bateria de ciclones (partição)", 6
)
ScreenBank = parallel(VibratingScreen, "classification.screen_bank", "Conjunto de peneiras", 2)
SpiralBank = parallel(GravitySeparator, "concentration.spiral_bank", "Bateria de espirais", 40)
MagneticBank = parallel(MagneticSeparator, "concentration.magnetic_bank", "Conjunto magnético", 4)
FlotationLines = parallel(FlotationBank, "concentration.flotation_lines", "Linhas de flotação", 2)
