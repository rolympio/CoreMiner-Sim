"""Pelotamento a frio: disco/tambor e peneira de rolos. Só massa e granulometria.

Aglomerante é uma espécie; umidade é a água da corrente. Sem gás nem temperatura.
"""

from collections.abc import Mapping
from typing import Any

import numpy as np
from numpy.typing import NDArray
from pydantic import Field, model_validator

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.stream import Stream


class BallingDiscParams(EquipmentParams):
    d63_um: float = Field(
        gt=0,
        description="Tamanho característico Rosin-Rammler (63,2% passante) das pelotas",
        json_schema_extra={"unit": "µm"},
    )
    uniformity: float = Field(
        gt=0,
        description="Índice de uniformidade n de Rosin-Rammler",
        json_schema_extra={"unit": "-"},
    )


class BallingDisc(Equipment[BallingDiscParams]):
    """A saída tem a distribuição declarada, independente do tamanho da alimentação.

    Não prevê crescimento: os parâmetros vêm de peneiramento da descarga real.
    """

    type_id = "pelletizing.balling_disc"
    version = "1"
    name = "Disco ou tambor de pelotamento"
    inputs = ("feed",)
    outputs = ("green_balls",)
    Params = BallingDiscParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"d63_um": 12500, "uniformity": 6}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        apertures = np.array(feed.grid.apertures_um)
        passing = 1 - np.exp(-((apertures / p.d63_um) ** p.uniformity))
        # A classe do topo recebe tudo acima da primeira peneira; o fundo, o restante.
        fractions = -np.diff(np.concatenate(([1.0], passing, [0.0])))
        solids = np.outer(fractions, feed.solids_by_species_tph)
        return {"green_balls": Stream(feed.grid, feed.species, solids, feed.water_tph)}


class RollerScreenParams(EquipmentParams):
    lower_cut_um: float = Field(
        gt=0, description="Corte inferior (d50)", json_schema_extra={"unit": "µm"}
    )
    upper_cut_um: float = Field(
        gt=0, description="Corte superior (d50)", json_schema_extra={"unit": "µm"}
    )
    sharpness: float = Field(
        gt=0, description="Nitidez dos dois cortes", json_schema_extra={"unit": "-"}
    )

    @model_validator(mode="after")
    def _ordered(self) -> "RollerScreenParams":
        if self.lower_cut_um >= self.upper_cut_um:
            raise ValueError("O corte inferior deve ser menor que o superior")
        return self


class RollerScreen(Equipment[RollerScreenParams]):
    """Três produtos. A umidade é igual nos três (a água acompanha os sólidos)."""

    type_id = "pelletizing.roller_screen"
    version = "1"
    name = "Peneira de rolos (dois cortes)"
    inputs = ("feed",)
    outputs = ("oversize", "product", "undersize")
    Params = RollerScreenParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"lower_cut_um": 9000, "upper_cut_um": 16000, "sharpness": 10}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        sizes = feed.grid.representative_um

        def retained(cut: float) -> NDArray[np.float64]:
            fraction: NDArray[np.float64] = 1 - np.exp(-np.log(2) * (sizes / cut) ** p.sharpness)
            return fraction

        above_lower = retained(p.lower_cut_um)
        oversize = above_lower * retained(p.upper_cut_um)
        splits = {
            "oversize": oversize,
            "product": above_lower - oversize,
            "undersize": 1 - above_lower,
        }
        total = feed.solids_total_tph
        outputs: dict[str, Stream] = {}
        for port, split in splits.items():
            solids = feed.solids_tph * split[:, None]
            share = solids.sum() / total if total > 0 else float(port == "product")
            outputs[port] = Stream(feed.grid, feed.species, solids, feed.water_tph * share)
        return outputs
