"""Contratos (Pydantic) da API local da aba Planta Virtual."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class VirtualPlantState(BaseModel):
    ua: str = "off"
    da: str = "off"


class VirtualPlantStatus(BaseModel):
    warning: str
    banner: str
    active: bool
    state: VirtualPlantState
    running: bool = False
    sim_time_s: float = 0.0
    speed: float = 1.0
    overruns: int = 0
    max_step_ms: float = 0.0
    error: str | None = None
    protocols: str = ""
    revision: int = 0
    ua_endpoint: str | None = None
    ua_namespace: str | None = None
    da_progid: str | None = None
    solver_warnings: list[str] = []


class VirtualPlantTag(BaseModel):
    id: str
    unit: str
    description: str
    writable: bool
    low: float | None
    high: float | None
    value: float | None
    quality: str
    timestamp: str
    sim_time_s: float
    group: str
    ua_nodeid: str
    da_itemid: str


class VirtualPlantControl(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["run", "pause", "step", "reset", "stop"]
    speed: float | None = Field(default=None, ge=0.1, le=10)


class VirtualPlantWrite(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    id: str
    value: float


class VirtualPlantHistory(BaseModel):
    time_s: list[float]
    series: dict[str, list[float | None]]


class VirtualPlantWriteRecord(BaseModel):
    tag: str
    value: float
    source: str
    sim_time_s: float
    timestamp: str
