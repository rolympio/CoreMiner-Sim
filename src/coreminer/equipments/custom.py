"""Separador definido pelo usuário: saídas nomeadas e distribuição declarada."""

from collections.abc import Mapping
from typing import Annotated, Any

import numpy as np
from pydantic import Field, model_validator

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.stream import Stream

Fraction = Annotated[float, Field(ge=0, le=1)]


class CustomParams(EquipmentParams):
    output_names: tuple[Annotated[str, Field(min_length=1, max_length=40)], ...] = Field(
        min_length=1,
        max_length=8,
        description="Nomes das saídas, um por linha",
        json_schema_extra={"unit": "-", "port_side": "outputs"},
    )
    recovery: tuple[tuple[Fraction, ...], ...] = Field(
        description="Fração por saída (linhas) e espécie (colunas); 1 coluna vale para todas",
        json_schema_extra={"unit": "-"},
    )
    water: tuple[Fraction, ...] = Field(
        description="Fração da água em cada saída", json_schema_extra={"unit": "-"}
    )

    @model_validator(mode="after")
    def _closes(self) -> "CustomParams":
        n = len(self.output_names)
        if len(set(self.output_names)) != n:
            raise ValueError("Nomes de saída repetidos")
        if len(self.recovery) != n or len(self.water) != n:
            raise ValueError(f"Informe {n} linhas de recuperação e {n} frações de água")
        if len({len(row) for row in self.recovery}) != 1 or not self.recovery[0]:
            raise ValueError("Todas as linhas de recuperação precisam do mesmo tamanho")
        if not np.allclose(np.sum(self.recovery, axis=0), 1, rtol=0, atol=1e-9):
            raise ValueError("Cada espécie (coluna) deve somar 1 entre as saídas")
        if not np.isclose(sum(self.water), 1, rtol=0, atol=1e-9):
            raise ValueError("As frações de água devem somar 1")
        return self


class CustomSeparator(Equipment[CustomParams]):
    type_id = "custom.separator"
    version = "1"
    name = "Equipamento personalizado"
    inputs = ("feed",)
    outputs: tuple[str, ...] = ("out_1", "out_2")
    Params = CustomParams

    def __init__(self, params: CustomParams) -> None:
        super().__init__(params)
        self.outputs = params.output_names

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "output_names": ["out_1", "out_2"],
            "recovery": [[0.5], [0.5]],
            "water": [0.5, 0.5],
        }

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        if len(p.recovery[0]) not in (1, len(feed.species)):
            raise ValueError(
                f"A recuperação precisa de 1 ou {len(feed.species)} colunas "
                f"({', '.join(s.id for s in feed.species)})"
            )
        return {
            name: Stream(
                feed.grid, feed.species, feed.solids_tph * np.array(row), feed.water_tph * water
            )
            for name, row, water in zip(p.output_names, p.recovery, p.water, strict=True)
        }
