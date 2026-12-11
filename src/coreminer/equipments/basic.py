"""Misturador, divisor e bomba de polpa (adição de água)."""

from collections.abc import Mapping
from typing import Any

from pydantic import Field

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.stream import WATER_DENSITY_T_M3, Stream, mix

_GRAVITY_M_S2 = 9.80665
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


class SlurryPumpParams(EquipmentParams):
    target_solids_percent: float = Field(
        default=0.0,
        ge=0,
        lt=100,
        description=("% de sólidos desejada na descarga (0 = desativado; calcula água sugerida)"),
        json_schema_extra={"unit": "%"},
    )
    head_m: float = Field(
        default=15.0,
        gt=0,
        description="Altura manométrica total (TDH) para cálculo de potência",
        json_schema_extra={"unit": "m"},
    )
    pump_efficiency: float = Field(
        default=0.65,
        gt=0,
        le=1,
        description="Eficiência global da bomba",
        json_schema_extra={"unit": "-"},
    )


class SlurryPump(Equipment[SlurryPumpParams]):
    """Bomba de polpa (MODSIM PUMP): conserva massa e calcula vazão, potência e diluição."""

    type_id = "core.slurry_pump"
    version = "1"
    name = "Bomba de polpa (MODSIM PUMP)"
    inputs = ("feed",)
    outputs = ("product",)
    Params = SlurryPumpParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "target_solids_percent": 0.0,
            "head_m": 15.0,
            "pump_efficiency": 0.65,
        }

    def _suggested_water(self, feed: Stream) -> float:
        p = self.params
        if p.target_solids_percent > 0 and feed.solids_total_tph > 0:
            target_water = (
                feed.solids_total_tph * (100.0 - p.target_solids_percent) / p.target_solids_percent
            )
            return max(0.0, target_water - feed.water_tph)
        return 0.0

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed = inputs["feed"]
        return {"product": Stream(feed.grid, feed.species, feed.solids_tph.copy(), feed.water_tph)}

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed, p = inputs["feed"], self.params
        rho_s = feed.solids_density_t_m3
        solids_m3h = (feed.solids_total_tph / rho_s) if rho_s else 0.0
        vol_m3h = solids_m3h + feed.water_tph / WATER_DENSITY_T_M3
        mass_tph = feed.solids_total_tph + feed.water_tph
        power_kw = (
            (mass_tph * 1000.0 / 3600.0) * _GRAVITY_M_S2 * p.head_m / (1000.0 * p.pump_efficiency)
            if mass_tph > 0
            else 0.0
        )
        ind: dict[str, float] = {
            "Vazão de polpa (m³/h)": vol_m3h,
            "Potência no eixo (kW)": power_kw,
        }
        if vol_m3h > 0:
            ind["Densidade da polpa (t/m³)"] = mass_tph / vol_m3h
        if p.target_solids_percent > 0:
            ind["Água de diluição sugerida (t/h)"] = self._suggested_water(feed)
        return ind

    def warnings(self, inputs: Mapping[str, Stream]) -> list[str]:
        feed, p = inputs["feed"], self.params
        if p.target_solids_percent > 0 and feed.solids_total_tph > 0:
            needed = self._suggested_water(feed)
            if needed > 1e-3:
                return [
                    f"polpa acima do % de sólidos alvo ({p.target_solids_percent:.1f}%): "
                    f"adicione {needed:.1f} t/h de água em um misturador"
                ]
        return []
