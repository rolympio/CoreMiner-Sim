---
name: coreminer-benchmark
description: >-
  Runs CoreMiner-Sim verification benchmarks (run_benchmark / coreminer
  benchmark) and explains tier-1 verification vs tier-2 code-to-code (King
  Ch. 10) vs tier-3 industrial plant validation without conflating them.
---

# CoreMiner Benchmark

## Finalidade e Pré-requisitos
Executar verificações reproduzíveis de conservação de massa, convergência e tempo de execução no solver oficial.
- **Ferramentas:** MCP `run_benchmark`, CLI `coreminer benchmark --json` (e, em ambiente local com repositório completo, `uv run pytest tests/test_ch10_benchmarks.py -v`).

## Procedimento
1. Execute `run_benchmark` para rodar os 3 circuitos oficiais de verificação (`grinding`, `pelletizing`, `iron_ore`).
2. Reporte sempre versão do CoreMiner, `tier` (`tier-1-verification`), tempos (`elapsed_ms`), iterações Wegstein e resíduos globais (`global_residual_tph`).
3. Diferencie explicitamente:
   - `tier-1-verification`: conservação de massa/água e convergência;
   - `tier-2-code-to-code`: paridade numérica com King (2001) Cap. 10 Ex. 10.1–10.5;
   - `tier-3-industrial-holdout`: validação com dados industriais reais (**atualmente inexistente**).
