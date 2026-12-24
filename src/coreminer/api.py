"""API HTTP local. Camada fina: o cálculo fica no núcleo, nunca aqui."""

import base64
import os
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from importlib.metadata import version
from typing import Annotated, Any, Literal
from urllib.parse import urlparse

from fastapi import Body, FastAPI, HTTPException, Query, Request, Response
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from coreminer.calibration import calibrate_cyclone
from coreminer.design.concentration_memory import concentration_memory
from coreminer.design.concentration_schema import ConcentrationRequest, ConcentrationResult
from coreminer.design.memory import calc_memory
from coreminer.design.optimize import design_grinding
from coreminer.design.schema import DesignRequest, DesignResult
from coreminer.design.synthesize import synthesize_circuit
from coreminer.equipment import load_equipment_types
from coreminer.example import example_project, iron_ore_project, pelletizing_project
from coreminer.mapping import Mapping, SheetView, inspect_sheet, read_mapped
from coreminer.mcp_server import handle_jsonrpc_message
from coreminer.plant.compare import CompareRequest, VariantResult, compare_variants
from coreminer.plant.export import build_xlsx, prompt_text
from coreminer.plant.study import PlantStudy, PlantStudyRequest, run_plant_study
from coreminer.project import SUPPORTED_FORMAT_VERSION, Project, SimulationResult, simulate
from coreminer.solver.circuit import UnitError
from coreminer.solver.fixed_point import ConvergenceError
from coreminer.spreadsheet import MAX_BYTES, read_feed_table, to_csv, to_xlsx
from coreminer.template import ImportPreview, build_template, read_template
from coreminer.user_models import (
    init_models_dir_from_env,
    load_errors,
    models_dir,
    reload_models,
)
from coreminer.virtual_plant.config import VirtualPlantConfig
from coreminer.virtual_plant.engine import PlantValueError
from coreminer.virtual_plant.schemas import (
    VirtualPlantControl,
    VirtualPlantHistory,
    VirtualPlantStatus,
    VirtualPlantTag,
    VirtualPlantWrite,
    VirtualPlantWriteRecord,
)
from coreminer.virtual_plant.service import SERVICE

_MAX_HTTP_BODY_BYTES = 5_000_000
_LOCAL_ORIGIN_HOSTS = {"127.0.0.1", "localhost", "::1"}


def _is_allowed_origin(origin: str) -> bool:
    extra = {
        o.strip().rstrip("/")
        for o in os.environ.get("COREMINER_ALLOWED_ORIGINS", "").split(",")
        if o.strip()
    }
    normalized = origin.strip().rstrip("/")
    if normalized in extra:
        return True
    parsed = urlparse(normalized)
    return parsed.scheme in {"http", "https"} and (parsed.hostname or "") in _LOCAL_ORIGIN_HOSTS


init_models_dir_from_env()


@asynccontextmanager
async def _lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    SERVICE.shutdown()  # derruba UA, DA e IPC da planta virtual sem processos/portas órfãos


app = FastAPI(title="CoreMiner Sim", version=version("coreminer"), lifespan=_lifespan)
_allowed_hosts = [
    h.strip()
    for h in os.environ.get("COREMINER_ALLOWED_HOSTS", "127.0.0.1,localhost,[::1]").split(",")
    if h.strip()
]
# Sem autenticação: só atende a máquina local por padrão (Host + Origin barram DNS rebinding/CSRF).
app.add_middleware(TrustedHostMiddleware, allowed_hosts=_allowed_hosts)


@app.middleware("http")
async def _security_origin_and_size_guard(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    origin = request.headers.get("origin")
    if origin and not _is_allowed_origin(origin):
        return JSONResponse(
            {"message": "Origem HTTP não autorizada para esta instância local do CoreMiner."},
            status_code=403,
        )
    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            if int(content_length) > _MAX_HTTP_BODY_BYTES:
                return JSONResponse(
                    {"message": "Corpo da requisição excede o limite de 5 MB."},
                    status_code=413,
                )
        except ValueError:
            return JSONResponse({"message": "Cabeçalho Content-Length inválido."}, status_code=400)
    return await call_next(request)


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
    sha256: str | None = None  # só modelos do usuário


class UserModelError(BaseModel):
    file: str
    message: str


class UserModels(BaseModel):
    folder: str | None
    errors: list[UserModelError]


class SimulationError(BaseModel):
    message: str
    unit: str | None = None


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError) -> Response:
    for item in error.errors():
        loc = item.get("loc", ())
        if loc and loc[-1] == "format_version":
            found = item.get("input")
            body = SimulationError(
                message=(
                    f"Versão de arquivo não suportada: {found!r} "
                    f"(este programa suporta apenas a versão {SUPPORTED_FORMAT_VERSION})."
                )
            )
            return JSONResponse(body.model_dump(), status_code=400)
    return await request_validation_exception_handler(request, error)


@app.exception_handler(ValueError)
@app.exception_handler(ConvergenceError)
@app.exception_handler(RuntimeError)
def simulation_error(_: Request, error: Exception) -> JSONResponse:
    unit = error.unit if isinstance(error, UnitError) else None
    body = SimulationError(message=str(error), unit=unit)
    return JSONResponse(body.model_dump(), status_code=400)


@app.get("/api/health")
def health() -> Health:
    return Health(status="ok", version=app.version)


@app.get("/api/equipment", operation_id="listEquipment")
def equipment() -> list[EquipmentType]:
    return [
        EquipmentType(
            type=cls.type_id,
            version=cls.version,
            name=cls.name,
            inputs=list(cls.inputs),
            outputs=list(cls.outputs),
            params_schema=cls.Params.model_json_schema(),
            sha256=getattr(cls, "sha256", None),
        )
        for _, cls in sorted(load_equipment_types().items())
    ]


@app.get("/api/user-models")
def user_model_status() -> UserModels:
    folder = models_dir()
    return UserModels(
        folder=None if folder is None else str(folder),
        errors=[UserModelError(file=e.file, message=e.message) for e in load_errors()],
    )


@app.post("/api/user-models/reload")
def reload_user_models() -> UserModels:
    reload_models()
    return user_model_status()


@app.get("/api/equipment/{type_id}/example")
def example_params(type_id: str, n_classes: int) -> dict[str, Any]:
    types = load_equipment_types()
    if type_id not in types or not 3 <= n_classes <= 101:
        raise ValueError("Tipo desconhecido ou número de classes fora de 3 a 101")
    return types[type_id].example_params(n_classes)


@app.get("/api/projects/example")
def example(kind: Literal["grinding", "pelletizing", "iron_ore"] = "grinding") -> Project:
    builders = {
        "grinding": example_project,
        "pelletizing": pelletizing_project,
        "iron_ore": iron_ore_project,
    }
    return builders[kind]()


@app.post("/api/projects/validate")
def validate_project(project: Project) -> Project:
    """Confere um arquivo aberto pelo usuário e preenche os valores padrão."""
    return project


@app.post(
    "/api/simulate", responses={400: {"model": SimulationError}}, operation_id="simulateProject"
)
def run_simulation(project: Project) -> SimulationResult:
    return simulate(project)


class DesignResponse(DesignResult):
    memory: dict[str, Any]


@app.post(
    "/api/design/grinding",
    responses={400: {"model": SimulationError}},
    operation_id="designGrinding",
)
def run_grinding_design(request: DesignRequest) -> DesignResponse:
    """Projeta o circuito de moagem a partir da meta de P80.

    A chamada é síncrona e pode levar de segundos a minutos conforme o `search_method`;
    nesta etapa não há cancelamento nem progresso.
    """
    result = design_grinding(request)
    return DesignResponse(**result.model_dump(), memory=calc_memory(request, result))


# Tetos do HTTP (controles de engenharia, não são física): o esquema aceita até 3600 s e 2000
# avaliações por candidato, o que prenderia um trabalhador do servidor por muito tempo.
HTTP_MAX_TIME_BUDGET_S = 300.0
HTTP_MAX_EVALUATIONS_PER_CANDIDATE = 100


class ConcentrationResponse(ConcentrationResult):
    memory: dict[str, Any]


@app.post(
    "/api/design/concentration",
    responses={400: {"model": SimulationError}},
    operation_id="designConcentration",
)
def run_concentration_design(request: ConcentrationRequest) -> ConcentrationResponse:
    """Sintetiza circuitos de concentração candidatos, simula e ranqueia (Etapa 2).

    Síncrono, sem cancelamento nem progresso. Tetos do servidor, aplicados a uma cópia do
    pedido e informados no resultado: `time_budget_s` acima de 300 s vira 300 s e
    `evaluations_per_candidate` acima de 100 vira 100.

    O relógio do teto começa ANTES do projeto da moagem primária (Etapa 1, cerca de 1 a 2 min
    no orçamento padrão), então a moagem consome o orçamento; mas o teto só é conferido ENTRE
    candidatos, e um candidato já iniciado termina. Cota real: aproximadamente
    max(moagem, 300 s) + um candidato. Um candidato tem até 100 avaliações nominais, e a evolução
    diferencial avalia no mínimo uma população inicial inteira (max(5, 2n) pontos, n = variáveis
    do candidato), então o número real de simulações pode passar do nominal (da ordem de 1 a 2
    min no maior circuito). A malha tem no máximo 20 aberturas (acima disso: 422).

    Com corte por tempo (`stopped_by == "time"`) o resultado não é reproduzível com a mesma
    semente e o ranking é enviesado a favor dos circuitos simples, avaliados primeiro.
    """
    updates: dict[str, Any] = {}
    if request.time_budget_s > HTTP_MAX_TIME_BUDGET_S:
        updates["time_budget_s"] = HTTP_MAX_TIME_BUDGET_S
    if request.evaluations_per_candidate > HTTP_MAX_EVALUATIONS_PER_CANDIDATE:
        updates["evaluations_per_candidate"] = HTTP_MAX_EVALUATIONS_PER_CANDIDATE
    effective = request.model_copy(update=updates) if updates else request
    result = synthesize_circuit(effective)
    memory_caps: dict[str, Any] = {}
    if "time_budget_s" in updates:
        result.experimental.append(
            f"Teto de tempo do servidor HTTP: time_budget_s pedido {request.time_budget_s:g} s "
            f"reduzido a {HTTP_MAX_TIME_BUDGET_S:g} s (controle de engenharia, não é física)."
        )
        result.search["http_time_budget_requested_s"] = request.time_budget_s
        memory_caps["http_time_cap"] = {
            "requested_s": request.time_budget_s,
            "applied_s": HTTP_MAX_TIME_BUDGET_S,
        }
    if "evaluations_per_candidate" in updates:
        result.experimental.append(
            "Teto do servidor HTTP: avaliações por candidato pedidas "
            f"{request.evaluations_per_candidate} reduzidas a "
            f"{HTTP_MAX_EVALUATIONS_PER_CANDIDATE} (controle de engenharia, não é física)."
        )
        result.search["http_evaluations_requested"] = request.evaluations_per_candidate
        memory_caps["http_evaluations_cap"] = {
            "requested": request.evaluations_per_candidate,
            "applied": HTTP_MAX_EVALUATIONS_PER_CANDIDATE,
        }
    memory = concentration_memory(effective, result) | memory_caps
    return ConcentrationResponse(**result.model_dump(), memory=memory)


@app.post("/api/export/{kind}", response_class=Response)
def export(kind: Literal["csv", "xlsx"], project: Project) -> Response:
    result = simulate(project)
    if kind == "csv":
        return Response(to_csv(project, result), media_type="text/csv")
    media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(to_xlsx(project, result), media_type=media)


@app.post("/api/import/feed")
def import_feed(
    species: Annotated[list[str], Query()],
    n_classes: Annotated[int, Query(ge=2, le=101)],
    data: Annotated[bytes, Body(media_type="application/octet-stream", max_length=MAX_BYTES)],
) -> list[list[float]]:
    return read_feed_table(data, species, n_classes)


class TemplateImport(BaseModel):
    project: Project
    file_base64: str = Field(max_length=MAX_BYTES * 4 // 3 + 16)


@app.post("/api/template", response_class=Response)
def template(project: Project) -> Response:
    media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    disposition = 'attachment; filename="planilha-modelo-coreminer.xlsx"'
    return Response(
        build_template(project), media_type=media, headers={"content-disposition": disposition}
    )


@app.post("/api/import/template")
def import_template(request: TemplateImport) -> ImportPreview:
    return read_template(_decode(request.file_base64), request.project)


def _decode(file_base64: str) -> bytes:
    try:
        return base64.b64decode(file_base64, validate=True)
    except ValueError:
        raise ValueError("Arquivo Excel inválido") from None


class InspectRequest(BaseModel):
    project: Project
    file_base64: str = Field(max_length=MAX_BYTES * 4 // 3 + 16)
    sheet: str | None = None


class MappedImport(BaseModel):
    project: Project
    file_base64: str = Field(max_length=MAX_BYTES * 4 // 3 + 16)
    mapping: Mapping


@app.post("/api/import/inspect")
def import_inspect(request: InspectRequest) -> SheetView:
    return inspect_sheet(_decode(request.file_base64), request.project, request.sheet)


@app.post("/api/import/mapped")
def import_mapped(request: MappedImport) -> ImportPreview:
    return read_mapped(_decode(request.file_base64), request.project, request.mapping)


class CalibrationRequest(BaseModel):
    project: Project
    unit: str
    water_to_underflow: float = Field(gt=0, lt=1)
    pressure_kpa: float | None = Field(default=None, gt=0)


class CalibrationResult(BaseModel):
    params: dict[str, float | int]
    rms_before_percent: float
    rms_after_percent: float
    warning: str = ""


@app.post("/mcp", operation_id="mcpCall")
def mcp_endpoint(payload: dict[str, Any]) -> Response:
    """Endpoint MCP Streamable HTTP (JSON-RPC 2.0) — bloqueia file_path e user_models."""
    reply = handle_jsonrpc_message(payload, allow_file_path=False)
    if reply is None:
        return Response(status_code=202)
    return JSONResponse(reply)


@app.post(
    "/api/calibrate/plitt",
    responses={400: {"model": SimulationError}},
    operation_id="calibratePlitt",
)
def calibrate(request: CalibrationRequest) -> CalibrationResult:
    found = calibrate_cyclone(
        request.project, request.unit, request.water_to_underflow, request.pressure_kpa
    )
    return CalibrationResult(
        params=found.params.model_dump(),
        rms_before_percent=found.rms_before_percent,
        rms_after_percent=found.rms_after_percent,
        warning=found.warning,
    )


@app.post(
    "/api/plant/study",
    responses={400: {"model": SimulationError}},
    operation_id="plantStudy",
)
def plant_study(request: PlantStudyRequest) -> PlantStudy:
    return run_plant_study(request)


@app.post(
    "/api/plant/compare",
    responses={400: {"model": SimulationError}},
    operation_id="plantCompare",
)
def plant_compare(request: CompareRequest) -> list[VariantResult]:
    return compare_variants(request)


@app.post(
    "/api/plant/study/xlsx", response_class=Response, responses={400: {"model": SimulationError}}
)
def plant_study_xlsx(request: PlantStudyRequest) -> Response:
    media = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    disposition = 'attachment; filename="estudo-engenharia-coreminer.xlsx"'
    return Response(
        build_xlsx(run_plant_study(request)),
        media_type=media,
        headers={"Content-Disposition": disposition},
    )


@app.get("/api/plant/prompt", response_class=Response)
def plant_prompt(fmt: Annotated[Literal["txt", "md"], Query()] = "md") -> Response:
    media = "text/markdown" if fmt == "md" else "text/plain"
    return Response(
        prompt_text(),
        media_type=f"{media}; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="prompt-atualizacao-custos.{fmt}"'},
    )


# ---- Planta Virtual (simulação dinâmica + OPC UA/DA) — laboratório local, loopback ------------
class VirtualPlantStart(BaseModel):
    project: Project
    config: VirtualPlantConfig = VirtualPlantConfig()


@app.get("/api/virtual-plant/status")
def virtual_plant_status() -> VirtualPlantStatus:
    return VirtualPlantStatus.model_validate(SERVICE.status())


@app.post("/api/virtual-plant/session", responses={400: {"model": SimulationError}})
def virtual_plant_start(request: VirtualPlantStart) -> VirtualPlantStatus:
    return VirtualPlantStatus.model_validate(SERVICE.create(request.project, request.config))


@app.post("/api/virtual-plant/control", responses={400: {"model": SimulationError}})
def virtual_plant_control(request: VirtualPlantControl) -> VirtualPlantStatus:
    return VirtualPlantStatus.model_validate(SERVICE.control(request.action, request.speed))


@app.get("/api/virtual-plant/tags", responses={400: {"model": SimulationError}})
def virtual_plant_tags(
    q: Annotated[str, Query(max_length=200)] = "",
    group: Annotated[str, Query(max_length=60)] = "",
    writable: bool | None = None,
) -> list[VirtualPlantTag]:
    return [VirtualPlantTag.model_validate(row) for row in SERVICE.tags(q, group, writable)]


@app.post("/api/virtual-plant/write", responses={400: {"model": SimulationError}})
def virtual_plant_write(request: VirtualPlantWrite) -> VirtualPlantStatus:
    try:
        SERVICE.write(request.id, request.value)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except PlantValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return VirtualPlantStatus.model_validate(SERVICE.status())


@app.get("/api/virtual-plant/history", responses={400: {"model": SimulationError}})
def virtual_plant_history(
    tags: Annotated[list[str], Query(max_length=12)],
    points: Annotated[int, Query(ge=1, le=1200)] = 600,
) -> VirtualPlantHistory:
    return VirtualPlantHistory.model_validate(SERVICE.history(tags, points))


@app.get("/api/virtual-plant/writes", responses={400: {"model": SimulationError}})
def virtual_plant_writes() -> list[VirtualPlantWriteRecord]:
    return [VirtualPlantWriteRecord.model_validate(r) for r in SERVICE.write_log()]


@app.get(
    "/api/virtual-plant/export.csv",
    response_class=Response,
    responses={400: {"model": SimulationError}},
)
def virtual_plant_export(
    history: bool = False, tags: Annotated[list[str] | None, Query(max_length=12)] = None
) -> Response:
    return Response(
        SERVICE.export_csv(history, tags),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="planta-virtual.csv"'},
    )
