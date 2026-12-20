---
name: coreminer-code-review
description: >-
  [INTERNAL DEV SKILL] Performs rigorous architectural, typing, contract, and
  anti-regression code review on CoreMiner-Sim PRs and commits. Use before
  merging changes to Python core, FastAPI API, React frontend, or CI workflows.
---

# CoreMiner Code Review (`[INTERNAL DEV SKILL]`)

> **Escopo:** Skill interna de revisão de código (não distribuir a usuários finais).

## Checklist Obrigatório de Revisão

1. **Isolamento do núcleo:** confirmar que nenhum módulo fora de `api.py`/`desktop.py` importa `fastapi`, `starlette` ou `uvicorn`.
2. **Solver único:** confirmar que nenhuma funcionalidade duplica o loop de ponto fixo, cálculo de balanço ou equações de equipamentos.
3. **Imutabilidade e fail-fast:** checar `frozen=True`, `extra="forbid"`, `allow_inf_nan=False`, arrays `writeable=False`, e exceções explícitas (`UnitError`, `ValueError`, `ConvergenceError`).
4. **Paridade de contratos:**
   - Mudou `api.py` ou schemas? Exigir `scripts/export_openapi.py` + `npm run gen:api --prefix web`.
   - Mudou equipamento ou parâmetros? Confirmar atualização de `web/src/help.ts`, `web/src/icons.tsx` e `Equipment.version`.
5. **Segurança e licenciamento:** nenhum `exec()`/upload não sanitizado, proteção de fórmulas em `.xlsx`/`.csv`, nenhuma alteração não autorizada em `LICENSE`/`LICENSING.md`.
6. **Qualidade executada:** exigir evidência real de `ruff check`, `ruff format --check`, `mypy`, `pytest`, `eslint`, `prettier` e `vitest` sem enfraquecer testes ou `golden_examples.json`.
