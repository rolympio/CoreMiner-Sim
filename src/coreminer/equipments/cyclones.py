"""Hidrociclones: curva de partição dada, ou prevista pelas correlações de Plitt (1976).

Todas as espécies seguem a mesma curva: não há classificação por densidade.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np
from pydantic import Field, model_validator

from coreminer.equipment import Equipment, EquipmentParams
from coreminer.stream import WATER_DENSITY_T_M3, Stream

_GRAVITY_M_S2 = 9.80665
_MIN_PRESSURE_KPA = 30.0
_MAX_PRESSURE_KPA = 250.0
_MAX_FEED_CV_PERCENT = 40.0
_MAX_UNDERFLOW_CV_PERCENT = 50.0


def _effective_d50_um(d50c_um: float, sharpness: float, water_split: float) -> float | None:
    """Tamanho de corte real (não corrigido), onde E(d) = 0,5. None se Rw >= 0,5."""
    if water_split >= 0.5:
        return None
    return float(d50c_um * (np.log(2 * (1 - water_split)) / np.log(2)) ** (1 / sharpness))


def _solids_volume_percent(stream: Stream) -> float | None:
    """Concentração volumétrica de sólidos Cv (%)."""
    rho_s = stream.solids_density_t_m3
    if rho_s is None:
        return 0.0 if stream.water_tph > 0 else None
    solids_m3h = stream.solids_total_tph / rho_s
    total_m3h = solids_m3h + stream.water_tph / WATER_DENSITY_T_M3
    return float(100 * solids_m3h / total_m3h)


def _cyclone_indicators(
    feed: Stream, d50c_um: float, sharpness: float, water_split: float
) -> dict[str, float]:
    indicators: dict[str, float] = {"d50c (µm)": d50c_um}
    d50_eff = _effective_d50_um(d50c_um, sharpness, water_split)
    if d50_eff is not None:
        indicators["d50 efetivo (µm)"] = d50_eff
    indicators["Nitidez m"] = sharpness
    indicators["Água ao underflow (%)"] = 100 * water_split
    under = _classify(feed, d50c_um, sharpness, water_split)["underflow"]
    if under.solids_mass_fraction is not None:
        indicators["% sólidos no underflow"] = 100 * under.solids_mass_fraction
    under_cv = _solids_volume_percent(under)
    if under_cv is not None:
        indicators["Cv no underflow (%)"] = under_cv
    return indicators


def _classify(
    feed: Stream, d50c_um: float, sharpness: float, water_split: float
) -> dict[str, Stream]:
    """Rosin-Rammler corrigida; o desvio de água arrasta a mesma fração de cada classe."""
    corrected = 1 - np.exp(-np.log(2) * (feed.grid.representative_um / d50c_um) ** sharpness)
    to_under = np.clip(water_split + (1 - water_split) * corrected, 0, 1)[:, None]

    def part(solids_split: np.ndarray, water_fraction: float) -> Stream:
        return Stream(
            feed.grid, feed.species, feed.solids_tph * solids_split, feed.water_tph * water_fraction
        )

    return {
        "overflow": part(1 - to_under, 1 - water_split),
        "underflow": part(to_under, water_split),
    }


class PartitionCycloneParams(EquipmentParams):
    d50c_um: float = Field(
        gt=0, description="Tamanho de corte corrigido", json_schema_extra={"unit": "µm"}
    )
    sharpness: float = Field(
        gt=0, description="Nitidez m da curva de partição", json_schema_extra={"unit": "-"}
    )
    water_to_underflow: float = Field(
        ge=0, lt=1, description="Fração da água para o underflow", json_schema_extra={"unit": "-"}
    )


class PartitionCyclone(Equipment[PartitionCycloneParams]):
    type_id = "grinding.partition_cyclone"
    version = "1"
    name = "Hidrociclone (curva de partição)"
    inputs = ("feed",)
    outputs = ("overflow", "underflow")
    Params = PartitionCycloneParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {"d50c_um": 125, "sharpness": 2, "water_to_underflow": 0.2}

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        p = self.params
        return _classify(inputs["feed"], p.d50c_um, p.sharpness, p.water_to_underflow)

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed, p = inputs["feed"], self.params
        if feed.solids_total_tph == 0:
            return {}
        return _cyclone_indicators(feed, p.d50c_um, p.sharpness, p.water_to_underflow)


def _cm(description: str) -> float:
    return Field(gt=0, description=description, json_schema_extra={"unit": "cm"})  # type: ignore[no-any-return]


def _factor(description: str) -> float:
    return Field(1.0, gt=0, description=description, json_schema_extra={"unit": "-"})


class PlittCycloneParams(EquipmentParams):
    cyclone_cm: float = _cm("Diâmetro do ciclone (Dc)")
    inlet_cm: float = _cm("Diâmetro da entrada (Di)")
    vortex_cm: float = _cm("Diâmetro do vortex finder (Do)")
    apex_cm: float = _cm("Diâmetro do ápex (Du)")
    free_vortex_cm: float = _cm("Altura livre de vórtice (h)")
    d50_factor: float = _factor("Fator de calibração do corte (F1)")
    split_factor: float = _factor("Fator de calibração da partição de fluxo (F2)")
    sharpness_factor: float = _factor("Fator de calibração da nitidez (F3)")
    pressure_factor: float = _factor("Fator de calibração da queda de pressão (F4)")

    @model_validator(mode="after")
    def _fits_inside(self) -> "PlittCycloneParams":
        if max(self.inlet_cm, self.vortex_cm, self.apex_cm) >= self.cyclone_cm:
            raise ValueError("Entrada, vortex e ápex devem ser menores que o ciclone")
        return self


@dataclass(frozen=True)
class PlittPerformance:
    d50c_um: float
    sharpness: float
    volume_to_underflow: float
    feed_l_min: float
    solids_volume_percent: float
    pressure_kpa: float


class PlittCyclone(Equipment[PlittCycloneParams]):
    """Forma publicada em https://help.syscad.net/Cyclone, para um ciclone.

    Aproximação herdada do protótipo: a fração de água ao underflow é a
    recuperação volumétrica Rv. As correlações são empíricas: calibrar F1-F3.
    """

    type_id = "grinding.plitt_cyclone"
    version = "2"
    name = "Hidrociclone (Plitt)"
    inputs = ("feed",)
    outputs = ("overflow", "underflow")
    Params = PlittCycloneParams

    @classmethod
    def example_params(cls, n_classes: int) -> dict[str, Any]:
        return {
            "cyclone_cm": 25,
            "inlet_cm": 6,
            "vortex_cm": 8,
            "apex_cm": 5,
            "free_vortex_cm": 60,
        }

    def performance(self, feed: Stream) -> PlittPerformance:
        g = self.params
        rho_s = feed.solids_density_t_m3
        if rho_s is None or rho_s <= WATER_DENSITY_T_M3:
            raise ValueError("Plitt exige polpa com sólidos mais densos que a água")
        solids_m3h = feed.solids_total_tph / rho_s
        total_m3h = solids_m3h + feed.water_tph / WATER_DENSITY_T_M3
        q = total_m3h * 1000 / 60
        cv = 100 * solids_m3h / total_m3h
        pulp_density = (feed.solids_total_tph + feed.water_tph) / total_m3h
        pressure_kpa = (
            g.pressure_factor
            * 1.88
            * q**1.78
            * np.exp(0.0055 * cv)
            / (
                g.cyclone_cm**0.37
                * g.inlet_cm**0.94
                * g.free_vortex_cm**0.28
                * (g.apex_cm**2 + g.vortex_cm**2) ** 0.87
            )
        )
        head_m = pressure_kpa / (_GRAVITY_M_S2 * pulp_density)

        d50 = (
            g.d50_factor
            * 50.5
            * g.cyclone_cm**0.46
            * g.inlet_cm**0.6
            * g.vortex_cm**1.21
            * np.exp(0.063 * cv)
            / (
                g.apex_cm**0.71
                * g.free_vortex_cm**0.38
                * q**0.45
                * (rho_s - WATER_DENSITY_T_M3) ** 0.5
            )
        )
        split = (
            g.split_factor
            * 1.9
            * (g.apex_cm / g.vortex_cm) ** 3.31
            * g.free_vortex_cm**0.54
            * (g.apex_cm**2 + g.vortex_cm**2) ** 0.36
            * np.exp(0.0054 * cv)
            / (head_m**0.24 * g.cyclone_cm**1.11)
        )
        rv = split / (1 + split)
        m = (
            g.sharpness_factor
            * 1.94
            * np.exp(-1.58 * rv)
            * (g.cyclone_cm**2 * g.free_vortex_cm / q) ** 0.15
        )
        if not (np.isfinite([d50, m]).all() and d50 > 0 and m > 0 and 0 < rv < 1):
            raise ValueError("Predição de Plitt fora do domínio numérico")
        return PlittPerformance(float(d50), float(m), float(rv), q, cv, float(pressure_kpa))

    def _calculate(self, inputs: Mapping[str, Stream]) -> dict[str, Stream]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0 and feed.water_tph == 0:  # estimativa inicial de reciclo
            return {"overflow": feed, "underflow": feed}
        p = self.performance(feed)
        return _classify(feed, p.d50c_um, p.sharpness, p.volume_to_underflow)

    def indicators(self, inputs: Mapping[str, Stream]) -> dict[str, float]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return {}
        p = self.performance(feed)
        return {
            "Pressão (kPa)": p.pressure_kpa,
            **_cyclone_indicators(feed, p.d50c_um, p.sharpness, p.volume_to_underflow),
        }

    def warnings(self, inputs: Mapping[str, Stream]) -> list[str]:
        feed = inputs["feed"]
        if feed.solids_total_tph == 0:
            return []
        p = self.performance(feed)
        found: list[str] = []
        if p.pressure_kpa < _MIN_PRESSURE_KPA:
            found.append(
                f"pressão baixa ({p.pressure_kpa:.1f} kPa < {_MIN_PRESSURE_KPA:g} kPa): "
                "classificação instável; confira a vazão ou o número de ciclones"
            )
        elif p.pressure_kpa > _MAX_PRESSURE_KPA:
            found.append(
                f"pressão alta ({p.pressure_kpa:.1f} kPa > {_MAX_PRESSURE_KPA:g} kPa): "
                "confira a vazão por ciclone ou use uma bateria em paralelo"
            )
        if p.solids_volume_percent > _MAX_FEED_CV_PERCENT:
            found.append(
                f"Cv na alimentação alto ({p.solids_volume_percent:.1f}% > "
                f"{_MAX_FEED_CV_PERCENT:g}%): polpa fora da faixa usual de Plitt"
            )
        under = _classify(feed, p.d50c_um, p.sharpness, p.volume_to_underflow)["underflow"]
        under_cv = _solids_volume_percent(under)
        if under_cv is not None and under_cv > _MAX_UNDERFLOW_CV_PERCENT:
            found.append(
                f"Cv no underflow alto ({under_cv:.1f}% > {_MAX_UNDERFLOW_CV_PERCENT:g}%): "
                "risco de cordão (roping); aumente o ápex ou a diluição"
            )
        return found
