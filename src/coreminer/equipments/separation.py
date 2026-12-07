"""Separação por recuperação declarada de cada espécie (primeira aproximação)."""

from collections.abc import Mapping
from typing import Annotated, Any

import numpy as np
from pydantic import Field

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.stream import Stream


class SpeciesSplitParams(EquipmentParams):
    recovery_to_concentrate: tuple[Annotated[float, Field(ge=0, le=1)], ...] = Field(
        min_length=1,
        description="Recuperação mássica ao concentrado, um valor por espécie na ordem do projeto",
        json_schema_extra={"unit": "-"},
    )
    water_to_concentrate: float = Field(
        ge=0, le=1, description="Fração da água ao concentrado", json_schema_extra={"unit": "-"}
    )


class SpeciesSplit(Equipment[SpeciesSplitParams]):
    """Não prevê desempenho: não depende de tamanho, liberação, campo ou reagentes.

    Serve para balanços de separadores magnéticos, flotação ou gravíticos com
    recuperações medidas.
    """

    type_id = "beneficiation.species_split"
    version = "1"
    name = "Separador por recuperação"
    inputs = ("feed",)
    outputs = ("concentrate", "tailings")
    Params = SpeciesSplitParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"recovery_to_concentrate": [0.9], "water_to_concentrate": 0.3}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if len(p.recovery_to_concentrate) != len(feed.species):
            raise ValueError(
                f"Informe {len(feed.species)} recuperações, uma por espécie "
                f"({', '.join(s.id for s in feed.species)})"
            )
        recovery = np.array(p.recovery_to_concentrate)

        def part(solids: np.ndarray, water_fraction: float) -> Stream:
            return Stream(feed.grid, feed.species, solids, feed.water_tph * water_fraction)

        return {
            "concentrate": part(feed.solids_tph * recovery, p.water_to_concentrate),
            "tailings": part(feed.solids_tph * (1 - recovery), 1 - p.water_to_concentrate),
        }
