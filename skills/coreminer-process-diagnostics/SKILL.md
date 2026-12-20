---
name: coreminer-process-diagnostics
description: >-
  Diagnoses operational bottlenecks, hydraulic warnings, roping risk, inert
  equipment, thickener overload, and recycle convergence failures from real
  CoreMiner-Sim simulation outputs.
---

# CoreMiner Process Diagnostics

## Finalidade e Pré-requisitos
Interpretar sistematicamente os indicadores, avisos e erros gerados pelo solver oficial do CoreMiner-Sim.
- **Ferramentas:** MCP `run_simulation`, `run_sensitivity_analysis` ou CLI `coreminer simulate`.

## Checklist de Diagnóstico
1. **Convergência e balanço:** inspecione `iterations`, `residual_history` e `global_residual_tph`. Em `ConvergenceError`, verifique se algum divisor devolve 100% ou se o corte do classificador está abaixo do $P_{80}$ alcançável pelo moinho.
2. **Hidráulica de ciclones (`PlittCyclone` / `CycloneBattery` / `SpeciesPlittCyclone`):** cheque pressão (`30–250 kPa`), $C_v$ da alimentação (`> 40%`), $C_v$ do underflow (`> 50%` — risco de *roping*) e critério Mular-Bhappu.
3. **Equipamentos inertes (`_inert`):** verifique avisos indicando que moagem moveu `< 1%` da massa ou classificação não separou por tamanho.
4. **Sobrecargas e faixas:** `AUF > 1.0` (`KarraScreen`), $\Psi_f > \Psi_{\max}$ (`KynchThickener`), $P_{80} > 212\,\mu\text{m}$ ou `% sólidos` fora de `15–55%` (`FlotationBank`), divergência `> 5%` de $P_{80}$ em `VerticalMill`.
5. **Calibração ausente:** destaque sempre todos os blocos listados em `example_units`.
