---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Arquitetura de Software do CoreMiner-Sim

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** `pyproject.toml`, `src/coreminer/**`, `web/package.json`, `web/src/**`, `coreminer.spec`, `installer/coreminer.iss`, `.github/workflows/*.yml`, `scripts/*.py`.

---

## 1. Visão Arquitetural em Camadas

O CoreMiner-Sim implementa uma separação rígida entre o **núcleo computacional puro** (sem dependências de HTTP/UI) e as camadas de **transporte (FastAPI)**, **interface gráfica (React/TS)** e **empacotamento desktop Windows**.

```mermaid
flowchart TB
  subgraph UI["Interface Web (web/src — React 19 + TypeScript + React Flow)"]
    APP["App.tsx (Process Simulation)"]
    CCDS_UI["DesignStudio.tsx (Circuit Design & Optimization)"]
    IMP_UI["ImportDialog.tsx & MappingDialog.tsx"]
    CLIENT["api/client.ts (openapi-fetch + schema.d.ts)"]
  end

  subgraph DELIVERY["Entrega Desktop / HTTP Local (127.0.0.1)"]
    DESKTOP["coreminer.desktop (PyInstaller / uvicorn / StaticFiles)"]
    API["coreminer.api (FastAPI — 16 rotas REST, TrustedHostMiddleware)"]
  end

  subgraph IO["Camada de Planilhas e Dados"]
    SPREAD["spreadsheet.py (XLSX 5 abas / CSV pt-BR)"]
    TPL["template.py (Planilha-modelo com _meta)"]
    MAP["mapping.py (Assistente Minha planilha)"]
  end

  subgraph CORE["Núcleo Científico Puro (sem FastAPI)"]
    PROJ["project.py (Project, simulate, solve, _add_grades, _inert)"]
    SOLVER["solver/circuit.py + fixed_point.py (DFS + Wegstein)"]
    CAL["calibration.py (least_squares F1–F4 Plitt)"]
    DESIGN["design/* (CCDS Etapa 1: DE/DIRECT/SHGO/DA/GP + Bond + Austin + Plitt)"]
    EQUIP["equipment.py + user_models.py (55 entry points + modelos/*.py)"]
    STREAM["sizing.py + stream.py (SizeGrid, Species, Stream imutável)"]
  end

  APP --> CLIENT
  CCDS_UI --> CLIENT
  IMP_UI --> CLIENT
  CLIENT -- "HTTP JSON / Blob (mesma origem)" --> API
  DESKTOP --> API
  API --> IO
  API --> PROJ
  API --> CAL
  API --> DESIGN
  IO --> PROJ
  PROJ --> SOLVER
  PROJ --> EQUIP
  CAL --> PROJ
  DESIGN --> PROJ
  SOLVER --> STREAM
  EQUIP --> STREAM
```

### Verificação da Regra de Isolamento do Núcleo
- **Confirmada no código:** apenas `src/coreminer/api.py:7-11` e `src/coreminer/desktop.py:11-12` importam `fastapi`/`uvicorn`. Todos os demais módulos (`sizing`, `stream`, `equipment`, `user_models`, `project`, `example`, `calibration`, `solver/*`, `equipments/*`, `design/*`, `spreadsheet`, `template`, `mapping`) são 100% independentes de framework web.
- **Ressalvas identificadas:**
  1. `pyproject.toml:8-16` declara `fastapi`, `uvicorn`, `openpyxl` e `defusedxml` como dependências obrigatórias (não como optional extras).
  2. `src/coreminer/__init__.py` está vazio (0 bytes) — ainda não há façade pública oficial de alto nível.
  3. Três importações tardias quebram ciclos internos: `equipment.py:64 → user_models.py`, `project.py:239 → example.py` e `design/completeness.py:15 → design/optimize.py`.

---

## 2. Inventário da API REST (`src/coreminer/api.py`)

A API expõe **16 endpoints** documentados em `web/openapi.json` (OpenAPI 3.1.0, gerado por `scripts/export_openapi.py`):

| Método | Rota | Linha (`api.py`) | Propósito |
|---|---|---|---|
| `GET` | `/api/health` | `93–95` | Status e versão do pacote |
| `GET` | `/api/equipment` | `98–111` | Catálogo dos 55 equipamentos + modelos do usuário + JSON Schema de parâmetros |
| `GET` | `/api/user-models` | `114–120` | Caminho da pasta `modelos` e erros de carga |
| `POST` | `/api/user-models/reload` | `123–126` | Limpa cache e recarrega arquivos `.py` de usuário |
| `GET` | `/api/equipment/{type_id}/example` | `129–134` | Parâmetros demonstrativos para `n_classes` (`3..101`) |
| `GET` | `/api/projects/example` | `137–144` | Retorna exemplo (`grinding`, `pelletizing` ou `iron_ore`) |
| `POST` | `/api/projects/validate` | `147–150` | Valida e normaliza `Project` |
| `POST` | `/api/simulate` | `153–155` | Executa `coreminer.project.simulate(project)` |
| `POST` | `/api/design/grinding` | `162–170` | Executa `design_grinding` + `calc_memory` (síncrono; s–min) |
| `POST` | `/api/export/{kind}` | `173–179` | Re-simula o projeto e exporta `.xlsx` ou `.csv` |
| `POST` | `/api/import/feed` | `182–188` | Importação legada simples de matriz de alimentação (≤ 2 MB) |
| `POST` | `/api/template` | `196–202` | Gera Planilha-Modelo `.xlsx` com aba oculta `_meta` |
| `POST` | `/api/import/template` | `205–207` | Lê e valida Planilha-Modelo (base64 ≤ 2 MB) → `ImportPreview` |
| `POST` | `/api/import/inspect` | `229–231` | Inspeciona `.xlsx` arbitrário (preview 25×30 + sugestão determinística de colunas) |
| `POST` | `/api/import/mapped` | `234–236` | Aplica `Mapping` e devolve `ImportPreview` |
| `POST` | `/api/calibrate/plitt` | `253–263` | Ajusta F1–F3 (e F4 com pressão) em `PlittCyclone` ou `CycloneBattery` |

### Tratamento de Erros e Limites HTTP
- `RequestValidationError` com `format_version` incompatível → HTTP `400` (`SimulationError`); demais erros Pydantic → HTTP `422`.
- `ValueError` (inclui `UnitError`) e `ConvergenceError` → HTTP `400` (`SimulationError(message, unit)`).
- **Lacuna:** `RuntimeError` (ex.: falha de convergência em `least_squares` em `calibration.py:78`) não possui exception handler dedicado e retorna HTTP `500`.
- **Segurança local:** `TrustedHostMiddleware(allowed_hosts=["127.0.0.1", "localhost"])` (`api.py:36`); sem autenticação; sem `CORSMiddleware`; sem timeout/cancelamento de jobs longos.

---

## 3. Pontos de Entrada para API Python, CLI e MCP (Sem Duplicar o Solver)

**Regra inegociável:** nenhuma camada futura (CLI, REST corporativa, MCP Server, Conector M365 Copilot) pode reimplementar equações de equipamentos ou loop de ponto fixo. Todas devem chamar exclusivamente as fachadas oficiais abaixo:

| Capacidade | Fachada Oficial | Arquivo e Linha |
|---|---|---|
| Simulação completa de projeto | `simulate(project: Project) -> SimulationResult` | `src/coreminer/project.py:238` |
| Simulação com matrizes brutas | `solve(project: Project) -> tuple[SizeGrid, dict[Port, Stream], CircuitResult]` | `src/coreminer/project.py:184` |
| Solver de circuito de baixo nível | `solve_circuit(units, connections, feeds, *, tolerance, relative_tolerance, max_iterations)` | `src/coreminer/solver/circuit.py:112` |
| Catálogo e JSON Schemas | `load_equipment_types()` + `cls.Params.model_json_schema()` | `src/coreminer/equipment.py:62` |
| Calibração de hidrociclone Plitt | `calibrate_cyclone(project, unit, water_to_underflow, pressure_kpa)` | `src/coreminer/calibration.py:91` |
| Calibração multi-campanha | `fit_plitt_factors(initial, observations)` | `src/coreminer/calibration.py:38` |
| Projeto inverso de moagem (CCDS) | `design_grinding(request, *, popsize=8, maxiter=25)` + `calc_memory(request, result)` | `src/coreminer/design/optimize.py:316`, `memory.py:92` |
| Inspeção e importação de planilhas | `inspect_sheet`, `read_mapped`, `build_template`, `read_template` | `src/coreminer/mapping.py`, `template.py` |
| Exportação de relatórios rastreáveis | `to_xlsx(project, result)` / `to_csv(project, result)` | `src/coreminer/spreadsheet.py` |

---

## 4. Frontend, Empacotamento e CI/CD

### 4.1 Frontend (`web/`)
- **Stack (`web/package.json`):** React `19.3.1`, TypeScript `~5.9`, Vite `8.4.1`, `@xyflow/react` `13.0.3`, `openapi-fetch` `0.17.0`, `lucide-react` `1.88.0`.
- **Contratos e testes:** `openapi-typescript` gera `web/src/api/schema.d.ts` a partir de `web/openapi.json`; Vitest `5.1.2` + Testing Library (`9` arquivos, `47` testes); ESLint 9 (`--max-warnings 0`, `jsx-a11y`, `react-hooks`) + Prettier.
- **Lógica duplicada no frontend (`web/src/model.ts:235-314, 442-476`):** `redistributeColumn` (re-malha de colunas granulométricas), `defaultBallMillMatrices` e `circulatingLoads` existem apenas em TypeScript e deverão ser migrados/espelhados no núcleo Python para reutilização por CLI/MCP.

### 4.2 Empacotamento Windows
- **PyInstaller (`coreminer.spec`):** build `onedir` a partir de `scripts/desktop_entry.py`, embutindo `web/dist`, metadados de pacote (`copy_metadata("coreminer")`), pasta `modelos/` com exemplo desativado `_ciclone_neural.py` e `THIRD_PARTY_LICENSES.txt` gerado por `scripts/third_party_licenses.py`.
- **Instalador (`installer/coreminer.iss`):** Inno Setup 6, x64, `PrivilegesRequired=lowest`, sem assinatura digital (Code Signing pendente — gera alerta SmartScreen).

### 4.3 CI/CD (`.github/workflows/`)
- **`ci.yml`:** 3 jobs (`core` Ubuntu: `ruff`, `mypy`, `pytest --cov`, `pip-audit`; `web` Ubuntu: checagem `openapi.json → schema.d.ts`, `eslint`, `prettier`, `vitest`, `vite build`, `npm audit --audit-level=high`; `windows-package` Windows: PyInstaller + licenças + `scripts/smoke_exe.py`).
- **`release.yml`:** disparado em tags `v*` ou manual; compila instalador Inno Setup e publica Release no GitHub.
- **`licensing-evidence.yml`:** em PRs para `main`, gera `python-metadata.json`, `npm-runtime.cdx.json` e `npm-all.spdx.json`.
- **Lacunas no CI:** não checa drift `api.py → web/openapi.json` (só `openapi.json → schema.d.ts`), pula `@pytest.mark.slow` sem job *nightly* e não executa os testes da `central-de-ajuda/`.

### 4.4 Planta Virtual (`coreminer.virtual_plant`, ADR-004)
- **Núcleo puro** (`engine`, `runtime`, `ipc`, `config`, `schemas`, `session`, `service`): relógio determinístico sobre `coreminer.project.simulate` (nenhum solver novo), datastore de tags com qualidade/timestamp, auditoria de escritas, bloqueio de `usuario.*`. Importa `fastapi` apenas em `api.py` (rotas `/api/virtual-plant/*`).
- **OPC UA** (`opc_ua.py`, extra opcional `opc`, `asyncua==3.0.1`): namespace `urn:coreminer:virtual-plant:1`, loopback, StatusCode por item.
- **OPC DA Classic** (`native/opcda/`): servidor COM out-of-process em C# (Softing OPC Classic SDK, MIT, commit pinado) que consome o runtime por IPC local autenticado (nunca o UA). Instalador MSI em `installer/virtual-plant/`.
- Modelo físico: quase-estacionário, classe D, **não validado com dados industriais reais** (`docs/models/virtual-plant-quasi-steady.md`). Manual: `docs/virtual_plant/MANUAL.md`.
