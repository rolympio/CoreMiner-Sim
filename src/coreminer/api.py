"""API HTTP local. Camada fina: o cálculo fica no núcleo, nunca aqui."""

from importlib.metadata import version
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from coreminer.equipment import load_equipment_types
from coreminer.example import example_project
from coreminer.project import Project, SimulationResult, simulate
from coreminer.solver.circuit import UnitError
from coreminer.solver.fixed_point import ConvergenceError

app = FastAPI(title="CoreMiner Sim", version=version("coreminer"))
# Sem autenticação: só atende a máquina local (o filtro de Host barra DNS rebinding).
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])


class Health(BaseModel):
    status: str
    version: str


class EquipmentType(BaseModel):
    type: str
    version: str
    name: str
    inputs: list[str]
    outputs: list[str]
    params_schema: dict[str, Any]


class SimulationError(BaseModel):
    message: str
    unit: str | None = None


@app.exception_handler(ValueError)
@app.exception_handler(ConvergenceError)
def simulation_error(_: Request, error: Exception) -> JSONResponse:
    unit = error.unit if isinstance(error, UnitError) else None
    body = SimulationError(message=str(error), unit=unit)
    return JSONResponse(body.model_dump(), status_code=400)


@app.get("/api/health")
def health() -> Health:
    return Health(status="ok", version=app.version)


@app.get("/api/equipment")
def equipment() -> list[EquipmentType]:
    return [
        EquipmentType(
            type=cls.type_id,
            version=cls.version,
            name=cls.name,
            inputs=list(cls.inputs),
            outputs=list(cls.outputs),
            params_schema=cls.Params.model_json_schema(),
        )
        for _, cls in sorted(load_equipment_types().items())
    ]


@app.get("/api/equipment/{type_id}/example")
def example_params(type_id: str, n_classes: int) -> dict[str, Any]:
    types = load_equipment_types()
    if type_id not in types or not 3 <= n_classes <= 101:
        raise ValueError("Tipo desconhecido ou número de classes fora de 3 a 101")
    return types[type_id].example_params(n_classes)


@app.get("/api/projects/example")
def example() -> Project:
    return example_project()


@app.post("/api/projects/validate")
def validate_project(project: Project) -> Project:
    """Confere um arquivo aberto pelo usuário e preenche os valores padrão."""
    return project


@app.post("/api/simulate", responses={400: {"model": SimulationError}})
def run_simulation(project: Project) -> SimulationResult:
    return simulate(project)
