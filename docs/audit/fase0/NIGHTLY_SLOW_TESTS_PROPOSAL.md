---
status: verified
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
---

# Execução dos 3 Testes `@pytest.mark.slow` e Proposta de Job *Nightly*

## 1. Justificativa Individual e Execução Real (2026-12-20)

Na configuração padrão de `pyproject.toml` (`addopts = "-m 'not slow'"`), 3 testes computacionalmente intensivos do **CoreMiner Circuit Design Studio (CCDS)** são excluídos do loop rápido de desenvolvimento para manter o PR CI abaixo de 3 minutos. Em atendimento à revisão do Gate 0 (Issue #52, `comment 7885805285`), **todos os 3 testes foram executados individualmente** com `uv run --no-sync pytest -m slow -v --no-cov`:

| # | Teste (`arquivo::função`) | O que verifica | Resultado Real | Motivo de ser marcado `slow` |
|---|---|---|---|---|
| 1 | `tests/test_design_benchmarks.py::test_benchmark_5_direct_ignores_seed_full_design` | Determinismo do otimizador `DIRECT` no projeto inverso completo (independe de `seed`) | **PASSED** | Executa múltiplas otimizações completas de circuito fechado |
| 2 | `tests/test_design_memory.py::test_default_budget_meets_target_for_several_seeds` | Estabilidade do orçamento padrão (`differential_evolution`) sob várias sementes aleatórias | **PASSED** | Roda múltiplas sementes de evolução diferencial com confirmação Wegstein |
| 3 | `tests/test_design_search.py::test_shgo_designs_with_default_budget` | Convergência do método global `SHGO` no orçamento padrão do CCDS | **PASSED** | Avaliação simplicial global de alta dimensionalidade |

**Resumo da execução real:** `3 passed, 446/425 deselected in 35.72s` (**100% de aprovação**, 0 falhas).

## 2. Proposta de Workflow GitHub Actions *Nightly* (Custo \$0 em Repositório Público)

Em vez de sobrecarregar cada push de PR, recomenda-se adicionar (em PR dedicado após aprovação do Gate 0) o workflow `.github/workflows/nightly-slow-tests.yml`:

```yaml
name: Nightly Slow & Consistency Checks
on:
  schedule:
    - cron: "0 6 * * *" # 03:00 BRT diariamente
  workflow_dispatch:

jobs:
  slow-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
      - run: uv sync --locked
      - run: uv run --no-sync pytest -m slow -v --no-cov
      - run: uv run --no-sync python scripts/check_docs_consistency.py
```

- **Custo adicional:** `\$0,00` (repositório público no GitHub Actions).
- **Benefício:** garante detecção diária de regressões nos otimizadores `DIRECT`, `SHGO` e multi-seed `DE` + checagem automatizada de *drift* documental.
