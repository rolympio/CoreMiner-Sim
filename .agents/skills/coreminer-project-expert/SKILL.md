---
name: coreminer-project-expert
description: >-
  [INTERNAL DEV SKILL] Authoritative knowledge router and engineering guide for
  the CoreMiner-Sim repository. Use before analyzing, auditing, debugging,
  testing, extending, or integrating CoreMiner-Sim (models, solver, API, CLI,
  MCP, spreadsheets, CCDS, or AI platforms) so decisions follow the verified
  codebase without duplicating functionality or relying on outdated root docs.
---

# CoreMiner-Sim Project Expert

Use esta skill como **ponto de entrada com carregamento progressivo** no repositório `CoreMiner-Sim`. Não leia toda a documentação de uma vez: consulte apenas os arquivos específicos indicados para a sua tarefa.

> **Classificação:** Skill interna de desenvolvimento/engenharia (não é plugin de usuário final). Para portabilidade entre plataformas e adaptadores Microsoft 365 Copilot, consulte [resources/PORTABILITY.md](./resources/PORTABILITY.md).

## 1. Verdades Fundamentais Verificadas (Commit `6469e75`, v`0.3.0`)

- **Núcleo puro Python 3.12 (`src/coreminer/`):** zero dependência de FastAPI/UI (exceto `api.py` e `desktop.py`), `SizeGrid` + `Stream` imutáveis, **55 equipamentos nativos** registrados via *entry points* `coreminer.equipment` (24 originais + 31 biblioteca King/MODSIM).
- **Solver único oficial:** `coreminer.project.simulate` / `solve` → `coreminer.solver.circuit.solve_circuit` (DFS back-edges + `TopologicalSorter` + Wegstein 1D salvaguardado em `fixed_point.py`, recusa balanço global aberto via `UnitError`). **Jamais criar um segundo solver.**
- **Módulos existentes além do simulador:** calibração Plitt F1–F4 (`calibration.py`), projeto inverso CCDS Etapa 1 (`design/`), planilhas Excel/CSV (`spreadsheet.py`, `template.py`, `mapping.py`), modelos do usuário locais (`user_models.py`, **proibidos em rede/MCP**), API REST FastAPI (16 rotas, sem auth, `127.0.0.1`), SPA React/TS (`web/`). **Não existe CLI ainda.**
- **Estado científico:** verificação de software e *code-to-code* (King Cap. 10) presentes; **NÃO validado com dados industriais reais**.
- **Drift conhecido:** `ARCHITECTURE.md` (raiz), `README.md`, `CLAUDE.md` e `docs/importacao-excel.md` estão parcialmente desatualizados. Priorize `src/coreminer/` e `docs/knowledge/`.

## 2. Roteamento Progressivo de Conhecimento

Consulte o índice completo em [references/quick-routing.md](./references/quick-routing.md) ou vá direto ao documento necessário em `docs/knowledge/`:

- **Visão geral e fatos:** `docs/knowledge/COREMINER_OVERVIEW.md`
- **Arquitetura, API REST, Frontend, CI/CD:** `docs/knowledge/ARCHITECTURE.md`
- **Modelos científicos, equações e 55 equipamentos:** `docs/knowledge/SCIENTIFIC_MODELS.md`, `MATHEMATICAL_EQUATIONS.md`, `EQUIPMENT_CATALOG.md`
- **Solver Wegstein, calibração e CCDS:** `docs/knowledge/SOLVER_INTERNALS.md`
- **Esquemas (`SizeGrid`, `Stream`, `Project`, `DesignRequest`):** `docs/knowledge/DATA_MODEL.md` e `UNITS_AND_CONVENTIONS.md`
- **Testes, benchmarks e evidências:** `docs/knowledge/VALIDATION_AND_BENCHMARKS.md`
- **Limitações, bugs conhecidos e o que NÃO existe:** `docs/knowledge/KNOWN_LIMITATIONS.md`
- **Segurança, dados industriais e licenciamento:** `docs/knowledge/SECURITY_REQUIREMENTS.md`
- **Integração IA, MCP e Microsoft 365 Copilot:** `docs/knowledge/AI_INTEGRATION_READINESS.md`
- **Regras de desenvolvimento e histórico:** `docs/knowledge/DEVELOPMENT_GUIDELINES.md`, `PROJECT_HISTORY.md`, `GLOSSARY.md`

## 3. Procedimentos Rápidos e Exemplos

1. **Verificar ambiente e catálogo real:** execute [scripts/verify_environment.py](./scripts/verify_environment.py):
   ```powershell
   uv run --no-sync python .agents/skills/coreminer-project-expert/scripts/verify_environment.py
   ```
2. **Criar e simular um projeto programaticamente:** consulte e adapte [examples/programmatic_simulation.py](./examples/programmatic_simulation.py).
3. **Executar suíte completa de verificação:**
   ```powershell
   uv run ruff check
   uv run mypy
   uv run pytest
   Set-Location web; npm run lint; npm test; npm run build
   ```
4. **Antes de planejar novas integrações (CLI/API/MCP/Copilot):** confirme que está reutilizando `simulate`, `solve`, `calibrate_cyclone`, `design_grinding`, `inspect_sheet`, `read_mapped`, `to_xlsx` e `load_equipment_types()` sem duplicar lógica física.
