"""Configuração persistida da sessão da planta virtual (separada do projeto estacionário)."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from coreminer.project import Project

from .engine import InstrumentFault, ParameterControl, ScheduledWrite, Settings, VirtualPlant


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class SettingsConfig(_Strict):
    step_s: Annotated[float, Field(ge=0.1, le=60)] = 1.0
    actuator_tau_s: Annotated[float, Field(ge=0, le=3600)] = 5.0
    sensor_tau_s: Annotated[float, Field(ge=0, le=3600)] = 2.0
    sensor_noise_relative: Annotated[float, Field(ge=0, le=1)] = 0.01
    disturbance_relative: Annotated[float, Field(ge=0, le=1)] = 0.0
    seed: int = 42


class ControlConfig(_Strict):
    unit: str
    field: str
    low: float
    high: float
    unit_of_measure: str = ""


class FaultConfig(_Strict):
    tag: str
    bias: float = 0.0
    drift_per_s: float = 0.0
    stuck: bool = False
    dropout: bool = False
    noise_abs: Annotated[float, Field(ge=0)] = 0.0
    quantum: Annotated[float, Field(ge=0)] = 0.0
    delay_s: Annotated[float, Field(ge=0, le=3600)] = 0.0


class EventConfig(_Strict):
    at_s: Annotated[float, Field(ge=0)]
    tag: str
    value: float


class VirtualPlantConfig(_Strict):
    """``format_version`` próprio: não altera o ``Project`` formato 1."""

    format_version: Literal[1] = 1
    settings: SettingsConfig = SettingsConfig()
    controls: list[ControlConfig] = []
    faults: list[FaultConfig] = []
    events: list[EventConfig] = []
    ua: bool = True
    da: bool = True
    ua_port: Annotated[int, Field(ge=1024, le=65535)] = 4840
    speed: Annotated[float, Field(ge=0.1, le=10)] = 1.0


def build_plant(project: Project, config: VirtualPlantConfig) -> VirtualPlant:
    return VirtualPlant(
        project,
        Settings(**config.settings.model_dump()),
        controls=tuple(ParameterControl(**c.model_dump()) for c in config.controls),
        faults={f.tag: InstrumentFault(**f.model_dump(exclude={"tag"})) for f in config.faults},
        events=tuple(ScheduledWrite(e.at_s, e.tag, e.value) for e in config.events),
    )
