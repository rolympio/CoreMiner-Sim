"""Moinho de bolas por balanço populacional (PBM), um misturador perfeito em regime."""

from collections.abc import Mapping
from typing import Any

import numpy as np
from pydantic import Field, model_validator

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.stream import Stream


class BallMillParams(EquipmentParams):
    selection_per_h: tuple[float, ...] = Field(
        description="Taxa de quebra S por classe, da mais grossa ao fundo",
        json_schema_extra={"unit": "1/h"},
    )
    breakage: tuple[tuple[float, ...], ...] = Field(
        description="b[i][j]: fração da classe j quebrada que vai para a classe i (i mais fina)",
        json_schema_extra={"unit": "-"},
    )
    residence_h: float = Field(
        gt=0, description="Tempo de residência médio", json_schema_extra={"unit": "h"}
    )

    @model_validator(mode="after")
    def _conserves_mass(self) -> "BallMillParams":
        n = len(self.selection_per_h)
        if n < 2 or len(self.breakage) != n or any(len(row) != n for row in self.breakage):
            raise ValueError("Seleção e quebra devem ter o mesmo número de classes (n e n x n)")
        s, b = np.array(self.selection_per_h), np.array(self.breakage)
        if np.any(s < 0) or s[-1] != 0:
            raise ValueError("Seleção não pode ser negativa e o fundo não quebra")
        if np.any(b < 0) or np.any(np.triu(b) != 0):
            raise ValueError("A quebra só pode levar a classes mais finas, sem valores negativos")
        if not np.allclose(b.sum(axis=0)[:-1], 1, rtol=0, atol=1e-10):
            raise ValueError("Cada coluna da quebra (exceto o fundo) deve somar 1")
        return self


class BallMill(Equipment[BallMillParams]):
    """(I + tau (I - B) S) saída = alimentação. Mesma cinética para todas as espécies.

    Não prevê potência (Bond/Morrell); S, B e tau vêm de ensaios ou calibração.
    """

    type_id = "grinding.ball_mill_pbm"
    version = "1"
    name = "Moinho de bolas (PBM)"
    inputs = ("feed",)
    outputs = ("product",)
    Params = BallMillParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        # 70% para a classe seguinte e 30% para o fundo, como no protótipo.
        breakage = np.zeros((n_classes, n_classes))
        for j in range(n_classes - 2):
            breakage[j + 1, j], breakage[-1, j] = 0.7, 0.3
        breakage[-1, -2] = 1
        selection = [*np.linspace(2.0, 0.7, n_classes - 1).round(3).tolist(), 0.0]
        return {"selection_per_h": selection, "breakage": breakage.tolist(), "residence_h": 0.45}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed, p = inputs["feed"], self.params
        n = feed.grid.n_classes
        if len(p.selection_per_h) != n:
            raise ValueError(f"Moinho parametrizado para {len(p.selection_per_h)} classes, não {n}")
        identity = np.eye(n)
        matrix = identity + p.residence_h * (identity - np.array(p.breakage)) @ np.diag(
            p.selection_per_h
        )
        out = np.linalg.solve(matrix, feed.solids_tph)
        return {"product": Stream(feed.grid, feed.species, out, feed.water_tph)}
