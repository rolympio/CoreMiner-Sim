"""Misturador e divisor ideais."""

from collections.abc import Mapping
from typing import Any

from pydantic import Field

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.stream import Stream, mix

_MIXER_PORTS = ("first", "second", "input_3", "input_4", "input_5", "input_6")


class MixerParams(EquipmentParams):
    n_inputs: int = Field(
        default=2,
        ge=2,
        le=len(_MIXER_PORTS),
        description="Número de entradas",
        json_schema_extra={"unit": "-", "port_side": "inputs", "port_names": list(_MIXER_PORTS)},
    )


class Mixer(Equipment[MixerParams]):
    type_id = "core.mixer"
    version = "1"
    name = "Misturador ideal"
    inputs: tuple[str, ...] = ("first", "second")
    outputs = ("product",)
    Params = MixerParams

    def __init__(self, params: MixerParams) -> None:
        super().__init__(params)
        self.inputs = _MIXER_PORTS[: params.n_inputs]

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        return {"product": mix([inputs[port] for port in self.inputs])}


class SplitterParams(EquipmentParams):
    fraction_to_first: float = Field(
        ge=0,
        le=1,
        description="Fração da alimentação (sólidos e água) para a primeira saída",
        json_schema_extra={"unit": "-"},
    )


class Splitter(Equipment[SplitterParams]):
    type_id = "core.splitter"
    version = "1"
    name = "Divisor ideal"
    inputs = ("feed",)
    outputs = ("first", "second")
    Params = SplitterParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"fraction_to_first": 0.5}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed = inputs["feed"]

        def part(fraction: float) -> Stream:
            return Stream(
                feed.grid, feed.species, feed.solids_tph * fraction, feed.water_tph * fraction
            )

        r = self.params.fraction_to_first
        return {"first": part(r), "second": part(1 - r)}
