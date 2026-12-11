"""Contrato de equipamento e descoberta de plugins."""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from functools import cache
from importlib.metadata import entry_points
from typing import Any, ClassVar

from pydantic import BaseModel, ConfigDict

from coreminer.stream import Stream

ENTRY_POINT_GROUP = "coreminer.equipment"


class EquipmentParams(BaseModel):
    """Base dos parâmetros. Cada campo declara description e unit."""

    model_config = ConfigDict(frozen=True, extra="forbid", allow_inf_nan=False)


class Equipment[P: EquipmentParams](ABC):
    type_id: ClassVar[str]  # "<pacote>.<equipamento>", gravado no arquivo de projeto
    version: ClassVar[str]  # muda quando o resultado numérico muda
    name: ClassVar[str]
    # Normalmente fixas na classe; equipamentos de portas variáveis as redefinem no __init__.
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    Params: ClassVar[type[EquipmentParams]]

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        """Valores demonstrativos para um equipamento recém-criado. Não são calibrados."""
        return {}

    def __init__(self, params: P) -> None:
        self.params = params

    def calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        if set(inputs) != set(self.inputs):
            raise ValueError(f"{self.type_id}: esperadas as portas {self.inputs}")
        outputs = self._calculate(inputs)
        if set(outputs) != set(self.outputs):
            raise ValueError(f"{self.type_id}: deveria devolver as portas {self.outputs}")
        bases = {(s.grid, s.species) for s in (*inputs.values(), *outputs.values())}
        if len(bases) > 1:
            raise ValueError(f"{self.type_id}: correntes sem base comum de malha e espécies")
        return outputs

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        """Grandezas de operação para o relatório (pressão, potência...)."""
        return {}

    def warnings(self, inputs: Mapping[str, Stream]) -> list[str]:
        """Avisos sobre a confiança no resultado (fora da faixa do modelo...)."""
        return []

    @abstractmethod
    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]: ...


def load_equipment_types() -> dict[str, type[Equipment[Any]]]:
    """Equipamentos instalados e modelos do usuário."""
    from coreminer.user_models import user_models  # importa este módulo

    return {**installed_types(), **user_models()}


@cache
def installed_types() -> dict[str, type[Equipment[Any]]]:
    """Plugins por entry point. Plugin quebrado ou duplicado é erro, não aviso.

    Em cache: a busca custa dezenas de ms e uma simulação a repetia várias vezes.
    """
    found: dict[str, type[Equipment[Any]]] = {}
    for entry in entry_points(group=ENTRY_POINT_GROUP):
        cls = entry.load()
        if not (isinstance(cls, type) and issubclass(cls, Equipment)):
            raise TypeError(f"Plugin {entry.name!r} não é um Equipment")
        if cls.type_id in found:
            raise ValueError(f"type_id duplicado: {cls.type_id}")
        for field, info in cls.Params.model_fields.items():
            extra = info.json_schema_extra
            if not info.description or not isinstance(extra, dict) or not extra.get("unit"):
                raise ValueError(f"{cls.type_id}.{field}: declare description e unit")
        found[cls.type_id] = cls
    return found
