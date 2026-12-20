# Tabela de Roteamento Rápido — CoreMiner-Sim

Use esta tabela para localizar o arquivo exato sem carregar documentação desnecessária.

| Pergunta / Tarefa | Consultar Primeiro (`docs/knowledge/`) | Código-Fonte Principal (`src/coreminer/`) |
|---|---|---|
| Como funciona o solver e reciclos Wegstein? | `SOLVER_INTERNALS.md` | `solver/circuit.py`, `solver/fixed_point.py` |
| Quais equipamentos existem e seus `type_id`? | `EQUIPMENT_CATALOG.md` | `pyproject.toml:19-74`, `equipments/*.py` |
| Qual a equação exata de um modelo? | `MATHEMATICAL_EQUATIONS.md`, `docs/models/*.md` | `equipments/*.py` (`_calculate`) |
| O que é implementado vs. parcial vs. inexistente? | `SCIENTIFIC_MODELS.md`, `KNOWN_LIMITATIONS.md` | `equipments/*.py`, `stream.py` |
| Qual o schema JSON de `Project` ou `DesignRequest`? | `DATA_MODEL.md` | `project.py`, `design/schema.py` |
| Quais unidades, peneiras e origens A–E valem? | `UNITS_AND_CONVENTIONS.md` | `sizing.py`, `stream.py`, `design/schema.py` |
| Quais endpoints REST existem? Existe CLI? | `ARCHITECTURE.md` | `api.py`, `desktop.py`, `web/openapi.json` |
| Como importar/exportar planilhas Excel/CSV? | `ARCHITECTURE.md`, `DATA_MODEL.md` | `spreadsheet.py`, `template.py`, `mapping.py` |
| Como calibrar Plitt ou otimizar moagem (CCDS)? | `SOLVER_INTERNALS.md`, `VALIDATION_AND_BENCHMARKS.md` | `calibration.py`, `design/optimize.py`, `design/search.py` |
| Quais bugs e riscos de segurança já são conhecidos? | `KNOWN_LIMITATIONS.md`, `SECURITY_REQUIREMENTS.md` | `template.py`, `mapping.py`, `user_models.py`, `comminution.py:468` |
| Qual a situação de licenciamento (MIT vs AGPL)? | `SECURITY_REQUIREMENTS.md`, `PROJECT_HISTORY.md` | `LICENSE`, `LICENSING.md`, `docs/licensing/RELEASE-GATES.md` |
| Como integrar MCP, Claude, Codex, Gemini ou M365 Copilot? | `AI_INTEGRATION_READINESS.md` | `project.py`, `api.py`, `equipment.py` |
| Onde ficam testes, golden examples e benchmarks? | `VALIDATION_AND_BENCHMARKS.md` | `tests/test_ch10_benchmarks.py`, `tests/test_design_benchmarks.py`, `tests/golden_examples.json` |
| Qual a identidade visual e pipeline de vídeo? | `UNITS_AND_CONVENTIONS.md`, `COREMINER_OVERVIEW.md` | `web/src/tokens.css`, `web/src/icons.tsx`, `central-de-ajuda/`, `coreminer-launch/` |
