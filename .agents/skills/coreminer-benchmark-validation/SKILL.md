---
name: coreminer-benchmark-validation
description: >-
  [INTERNAL DEV SKILL] Executes and evaluates CoreMiner-Sim scientific
  benchmarks (R. P. King Chapter 10 code-to-code benchmarks, CCDS search-method
  benchmarks, and future Benchmark Runner suites) while enforcing strict
  distinction between software verification and industrial plant validation.
---

# CoreMiner Benchmark Validation (`[INTERNAL DEV SKILL]`)

> **Escopo:** Skill interna de benchmarking científico (não distribuir a usuários finais).

## Suítes de Benchmark Existentes

1. **King Cap. 10 (*code-to-code*):** `uv run pytest tests/test_ch10_benchmarks.py -v` (Exemplos 10.1 a 10.6 + Cone de Reichert + testes de sanidade dos 31 modelos King).
2. **CCDS (critérios sintéticos):** `uv run pytest tests/test_design_benchmarks.py -v` (e `-m slow` para orçamento completo de 624 avaliações).
3. **Comparativo de métodos de busca:** `uv run python scripts/bench_search_methods.py` (`differential_evolution`, `direct`, `shgo`, `dual_annealing`, `bayesian`).

## Taxonomia Obrigatória nos Relatórios

Rotule explicitamente cada evidência como:
- `tier-1-verification` (balanço de massa, invariantes, `golden_examples.json`);
- `tier-2-code-to-code` (comparação contra livro/simulador de referência);
- `tier-3-industrial-holdout` (dados reais de planta com separação calibração/teste — **atualmente ausente**).

Registre sempre: commit SHA, versão do pacote, semente (`seed`), tempo de execução, métricas de erro (RMSE/MAE/resíduo) e limitações observadas.
