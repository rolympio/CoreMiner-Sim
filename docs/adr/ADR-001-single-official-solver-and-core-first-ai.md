# ADR-001 — Preservação do Solver Oficial e Arquitetura Core-First para Integração com IA

- **Identificador:** `ADR-001`
- **Data:** 2026-12-20
- **Status:** Proposto (submetido ao Gate 0 / Gate 1)
- **Responsável:** Google Antigravity (sujeito à revisão de ChatGPT e aprovação de Ricardo Olympio de Freitas)
- **Issue:** #52 (`CONS-2026-12-20-001`, https://github.com/rolympio/CoreMiner-Sim/issues/52)
- **Pull Request:** #51 (https://github.com/rolympio/CoreMiner-Sim/pull/51)
- **Commit:** `37133f8` (sobre baseline `6469e7500d944b3b1507787ca72f975587e79532`)

## Contexto

A iniciativa **CoreMiner AI Integration** exige expor o CoreMiner-Sim via API Python pública, CLI, REST API corporativa, MCP Server, Microsoft 365 Copilot, Excel e modelos locais *air-gapped*. A auditoria da Fase Zero confirmou que o núcleo atual em `src/coreminer/` já é 100% livre de FastAPI/UI (exceto `api.py` e `desktop.py`), possui 55 equipamentos nativos com JSON Schema autodescritivo e cobertura de testes de 100% no solver (`solve_circuit` / `solve_fixed_point`).

## Alternativas Consideradas

1. **Reimplementar equações/balanços em microserviço ou scripts de IA:** rejeitada — viola integridade científica, duplica manutenção e cria divergência silenciosa de resultados.
2. **Conectar agentes de IA diretamente ao código interno de `equipments/`:** rejeitada — ignora checagem de balanço global, detecção de equipamentos inertes (`_inert`), avisos de versão/SHA-256 e marcação de `example_units`.
3. **Arquitetura *Core-First* sobre as fachadas oficiais do núcleo (Escolhida):** expor API Python pública, CLI, REST corporativa e MCP Dual-Transport (`stdio` + `Streamable HTTP`) chamando exclusivamente `project.simulate`, `project.solve`, `solver.circuit.solve_circuit`, `calibration.calibrate_cyclone`, `design.optimize.design_grinding`, `mapping.inspect_sheet`/`read_mapped` e `spreadsheet.to_xlsx`.

## Decisão

Adotar a arquitetura **Core-First / Single Source of Truth**: **nenhum segundo solver será criado**. Toda ferramenta de IA, CLI, API ou conector apenas valida contratos, orquestra chamadas e apresenta resultados gerados pelo solver oficial, propagando obrigatoriamente `warnings`, `example_units`, origens `A–E` e o aviso de ausência de validação industrial em planta.

## Fundamentação

- Elimina divergência entre interface web, CLI, API e agentes de IA.
- Reaproveita 95% de cobertura de testes (100% no solver/API/project/stream/sizing) e esquemas Pydantic rígidos (`extra="forbid"`, `allow_inf_nan=False`).
- Garante que LLMs nunca executem cálculos físicos nem fabriquem resultados numéricos.

## Impactos

- **Positivos:** rastreabilidade única, menor custo de manutenção, conformidade científica e facilidade de auditoria.
- **Negativos / Requisitos:** exige criar façade pública em `src/coreminer/__init__.py`, separar dependências web em *optional extras*, corrigir vulnerabilidades de I/O (`template.py`, `mapping.py`) e adicionar *hard kill-switch* de `user_models.py` em deployments de rede.
