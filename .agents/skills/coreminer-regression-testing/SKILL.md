---
name: coreminer-regression-testing
description: >-
  [INTERNAL DEV SKILL] Runs and interprets the full CoreMiner-Sim regression
  suite (Ruff, Mypy strict, Pytest with coverage, golden examples, Vitest,
  ESLint/Prettier, and optional slow/exe smoke checks). Use before claiming any
  change is verified or ready for review.
---

# CoreMiner Regression Testing (`[INTERNAL DEV SKILL]`)

> **Escopo:** Skill interna de verificação e regressão (não distribuir a usuários finais).

## Comandos Padrão de Verificação

```powershell
# 1. Backend Python
uv run ruff check
uv run ruff format --check
uv run mypy
uv run pytest

# 2. Testes lentos do CCDS (quando alterar coreminer.design ou solver)
uv run pytest -m slow

# 3. Frontend Web (executar dentro de web/ com letra do drive consistente no Windows)
Set-Location web
npm run lint
npm test
npm run build
```

## Regras Críticas

- **Nunca editar `tests/golden_examples.json` para silenciar regressão.** Qualquer alteração em golden examples exige explicação física/matemática e aprovação do mantenedor.
- **Não executar `uv run` concorrente sincronizando o mesmo `.venv`** no Windows (use `--no-sync` para comandos paralelos somente leitura).
- Reporte sempre contagens reais (`passed`, `deselected`, cobertura %, tempo e erros), nunca suposições.
