---
description: Preservação do solver oficial, fronteiras de camadas e compatibilidade de contratos no CoreMiner-Sim.
---

# Regra 02 — Solver Oficial, Arquitetura e Compatibilidade

1. **Solver único:** nunca criar um segundo solver de fluxograma ou de ponto fixo. CLI, REST, MCP, plugins Copilot e scripts devem invocar exclusivamente `coreminer.project.simulate`, `coreminer.project.solve` ou `coreminer.solver.circuit.solve_circuit`.
2. **Isolamento do núcleo:** módulos em `src/coreminer/` (exceto `api.py` e `desktop.py`) não podem importar `fastapi`, `starlette`, `uvicorn` nem código de UI.
3. **Imutabilidade e falha explícita:** preservar `SizeGrid`, `Stream` (`writeable=False`) e `EquipmentParams` (`frozen=True`, `extra="forbid"`, `allow_inf_nan=False`). Entradas inválidas ou desbalanço devem levantar exceção (`ValueError`, `UnitError`, `ConvergenceError`).
4. **Compatibilidade de contratos:** manter compatibilidade de `Project` (`format_version = 1`), *entry points* `coreminer.equipment`, `DesignRequest` e paridade OpenAPI (`scripts/export_openapi.py` → `web/openapi.json` → `npm run gen:api --prefix web`).
5. **Idioma e unidades:** código/identificadores em inglês com unidade explícita no nome (`_tph`, `_um`, `_kpa`, `_kw`, `_t_m3`); textos de usuário e documentação em português brasileiro.
