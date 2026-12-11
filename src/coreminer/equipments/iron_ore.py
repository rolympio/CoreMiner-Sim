"""Britagem, peneiramento, concentração e desaguamento para beneficiamento.

Fontes e hipóteses em ARCHITECTURE.md. Nenhum parâmetro é calibrado.
"""

from collections.abc import Mapping
from typing import Annotated, Any

import numpy as np
from numpy.typing import NDArray
from pydantic import Field, model_validator

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.stream import Stream

Vector = NDArray[np.float64]
Fraction = Annotated[float, Field(ge=0, le=1)]
_MAX_FLOTATION_P80_UM = 212.0
_MIN_FLOTATION_SOLIDS_PERCENT = 15.0
_MAX_FLOTATION_SOLIDS_PERCENT = 55.0


def _unit(description: str, unit: str, **constraints: Any) -> Any:
    return Field(description=description, json_schema_extra={"unit": unit}, **constraints)


def _split(
    feed: Stream, solids_to_first: Vector, water_to_first: float, ports: tuple[str, str]
) -> dict[str, Stream]:
    """solids_to_first: fração por classe (coluna) ou por espécie (linha), em [0, 1]."""

    def part(solids: Vector, water: float) -> Stream:
        return Stream(feed.grid, feed.species, solids, water)

    first = feed.solids_tph * solids_to_first
    return {
        ports[0]: part(first, feed.water_tph * water_to_first),
        ports[1]: part(feed.solids_tph - first, feed.water_tph * (1 - water_to_first)),
    }


class CrusherParams(EquipmentParams):
    k1_um: float = _unit("K1: abaixo disso a partícula não é britada", "µm", gt=0)
    k2_um: float = _unit("K2: acima disso toda partícula é britada", "µm", gt=0)
    k3: float = _unit("K3: forma da função de classificação", "-", gt=0)
    phi: Fraction = _unit("Quebra de Austin: peso do termo fino", "-")
    gamma: float = _unit("Quebra de Austin: expoente fino", "-", gt=0)
    beta: float = _unit("Quebra de Austin: expoente grosso", "-", gt=0)

    @model_validator(mode="after")
    def _ordered(self) -> "CrusherParams":
        if self.k1_um >= self.k2_um:
            raise ValueError("K1 deve ser menor que K2")
        return self


class Crusher(Equipment[CrusherParams]):
    """Whiten: P = (I - C)(I - BC)^-1 F, com a função de quebra de Austin."""

    type_id = "comminution.whiten_crusher"
    version = "1"
    name = "Britador (Whiten)"
    inputs = ("feed",)
    outputs = ("product",)
    Params = CrusherParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"k1_um": 6000, "k2_um": 20000, "k3": 2.3, "phi": 0.4, "gamma": 0.8, "beta": 3}

    def _matrices(self, feed: Stream) -> tuple[Vector, Vector]:
        p, n = self.params, feed.grid.n_classes
        d = feed.grid.representative_um
        position = np.clip((p.k2_um - d) / (p.k2_um - p.k1_um), 0, 1)
        classification = 1 - position**p.k3
        classification[-1] = 0  # o fundo não é britado
        apertures = np.array(feed.grid.apertures_um)
        breakage = np.zeros((n, n))
        for j in range(n - 1):
            # Passante acumulado dos filhos em cada abertura abaixo da classe j.
            ratio = apertures[j:] / apertures[j]
            passing = p.phi * ratio**p.gamma + (1 - p.phi) * ratio**p.beta
            breakage[j + 1 :, j] = -np.diff(np.append(passing, 0.0))
        return np.diag(classification), breakage

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed = inputs["feed"]
        c, b = self._matrices(feed)
        identity = np.eye(feed.grid.n_classes)
        out = (identity - c) @ np.linalg.solve(identity - b @ c, feed.solids_tph)
        return {"product": Stream(feed.grid, feed.species, np.clip(out, 0, None), feed.water_tph)}


class ScreenParams(EquipmentParams):
    d50_um: float = _unit("Tamanho de corte corrigido", "µm", gt=0)
    sharpness: float = _unit("Nitidez do corte", "-", gt=0)
    water_to_oversize: float = _unit(
        "Água ao oversize (leva a mesma fração de cada classe)", "-", ge=0, lt=1
    )


class VibratingScreen(Equipment[ScreenParams]):
    type_id = "classification.screen"
    version = "1"
    name = "Peneira vibratória"
    inputs = ("feed",)
    outputs = ("oversize", "undersize")
    Params = ScreenParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"d50_um": 8000, "sharpness": 6, "water_to_oversize": 0.03}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        size = feed.grid.representative_um
        corrected = 1 - np.exp(-np.log(2) * (size / p.d50_um) ** p.sharpness)
        to_over = p.water_to_oversize + (1 - p.water_to_oversize) * corrected
        return _split(feed, to_over[:, None], p.water_to_oversize, self.outputs)


class GravityParams(EquipmentParams):
    rho50_t_m3: float = _unit("Densidade de corte", "t/m³", gt=0)
    ep_t_m3: float = _unit("Ecart probable (Ep): quanto menor, mais nítido", "t/m³", gt=0)
    water_to_concentrate: Fraction = _unit("Fração da água ao concentrado", "-")


class GravitySeparator(Equipment[GravityParams]):
    """Curva de Tromp logística por densidade da espécie; não depende do tamanho."""

    type_id = "concentration.gravity"
    version = "1"
    name = "Espiral / separador gravítico"
    inputs = ("feed",)
    outputs = ("concentrate", "tailings")
    Params = GravityParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"rho50_t_m3": 3.7, "ep_t_m3": 0.35, "water_to_concentrate": 0.25}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        density = np.array([s.density_t_m3 for s in feed.species])
        exponent = np.clip(np.log(3) * (p.rho50_t_m3 - density) / p.ep_t_m3, -700, 700)
        to_concentrate = 1 / (1 + np.exp(exponent))
        return _split(feed, to_concentrate, p.water_to_concentrate, self.outputs)


class FlotationParams(EquipmentParams):
    cells: int = _unit("Número de células iguais em série", "-", ge=1, le=100)
    residence_min: float = _unit("Tempo de residência por célula", "min", gt=0)
    rate_per_min: tuple[Annotated[float, Field(ge=0)], ...] = _unit(
        "Constante cinética de cada espécie, na ordem do projeto", "1/min", min_length=1
    )
    water_to_froth: Fraction = _unit("Fração da água à espuma", "-")
    entrainment: Fraction = _unit("Grau de arraste mecânico", "-")
    cell_volume_m3: float = _unit(
        "Volume de cada célula; 0 usa o tempo de residência informado", "m³", default=0, ge=0
    )
    gas_holdup: float = _unit("Fração do volume ocupada por ar", "-", default=0.15, ge=0, lt=1)

    def residence(self, feed: Stream) -> float:
        """Minutos por célula; com volume, usa a vazão de polpa que entra no banco."""
        if self.cell_volume_m3 == 0:
            return self.residence_min
        solids = sum(
            m / s.density_t_m3
            for m, s in zip(feed.solids_by_species_tph, feed.species, strict=True)
        )
        flow_m3_min = float(solids + feed.water_tph) / 60
        if flow_m3_min <= 0:
            return self.residence_min
        return self.cell_volume_m3 * (1 - self.gas_holdup) / flow_m3_min


class FlotationBank(Equipment[FlotationParams]):
    """R = 1 - (1 + k tau)^-N, mais arraste = grau x recuperação de água.

    Na flotação reversa de minério de ferro, o concentrado de ferro é o "tails".
    """

    type_id = "concentration.flotation"
    version = "1"
    name = "Banco de flotação"
    inputs = ("feed",)
    outputs = ("froth", "tails")
    Params = FlotationParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "cells": 6,
            "residence_min": 3,
            "rate_per_min": [0.02, 0.5],
            "water_to_froth": 0.2,
            "entrainment": 0.2,
        }

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if len(p.rate_per_min) != len(feed.species):
            raise ValueError(
                f"Informe {len(feed.species)} constantes cinéticas, uma por espécie "
                f"({', '.join(s.id for s in feed.species)})"
            )
        true = 1 - (1 + np.array(p.rate_per_min) * p.residence(feed)) ** -p.cells
        total = true + (1 - true) * p.entrainment * p.water_to_froth
        return _split(feed, total, p.water_to_froth, self.outputs)

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        return {"Residência por célula (min)": self.params.residence(inputs["feed"])}

    def warnings(self, inputs: Mapping[str, Stream]) -> list[str]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return []
        found: list[str] = []
        by_size = feed.solids_by_size_tph
        p80 = feed.grid.size_at_passing(by_size, 0.8)
        if p80 is not None and p80 > _MAX_FLOTATION_P80_UM:
            found.append(
                f"P80 na alimentação alto ({p80:.0f} µm > {_MAX_FLOTATION_P80_UM:g} µm): "
                "partículas grossas não flotam na prática; confira a moagem/classificação"
            )
        elif (
            p80 is None
            and feed.grid.apertures_um[0] > _MAX_FLOTATION_P80_UM
            and float(feed.grid.cumulative_passing(by_size)[0]) < 0.8
        ):
            found.append(
                f"P80 na alimentação acima de {feed.grid.apertures_um[0]:g} µm "
                f"(limite usual ≤ {_MAX_FLOTATION_P80_UM:g} µm): "
                "partículas grossas não flotam na prática"
            )
        fraction = feed.solids_mass_fraction
        if fraction is not None:
            solids_pct = 100 * fraction
            if not _MIN_FLOTATION_SOLIDS_PERCENT <= solids_pct <= _MAX_FLOTATION_SOLIDS_PERCENT:
                found.append(
                    f"% sólidos na alimentação fora da faixa usual ({solids_pct:.1f}%, "
                    f"típico {_MIN_FLOTATION_SOLIDS_PERCENT:g}–{_MAX_FLOTATION_SOLIDS_PERCENT:g}%)"
                )
        return found


class ThickenerParams(EquipmentParams):
    solids_recovery: Fraction = _unit("Fração dos sólidos ao underflow", "-")
    underflow_solids_percent: float = _unit(
        "% de sólidos em massa no underflow (torta)", "%", gt=0, le=100
    )


class Thickener(Equipment[ThickenerParams]):
    """Balanço para espessador ou filtro; não dimensiona área."""

    type_id = "dewatering.thickener"
    version = "1"
    name = "Espessador / filtro"
    inputs = ("feed",)
    outputs = ("underflow", "overflow")
    Params = ThickenerParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"solids_recovery": 0.995, "underflow_solids_percent": 65}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        solids = feed.solids_total_tph * p.solids_recovery
        water = solids * (100 - p.underflow_solids_percent) / p.underflow_solids_percent
        if water > feed.water_tph * (1 + 1e-9):
            raise ValueError(
                f"Água insuficiente: o underflow pede {water:.2f} t/h e entram "
                f"{feed.water_tph:.2f} t/h"
            )
        share = min(water / feed.water_tph, 1.0) if feed.water_tph > 0 else 0.0
        return _split(feed, np.float64(p.solids_recovery), share, self.outputs)  # type: ignore[arg-type]
