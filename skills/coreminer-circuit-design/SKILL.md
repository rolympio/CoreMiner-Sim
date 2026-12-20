---
name: coreminer-circuit-design
description: >-
  Proposes and compares mineral processing circuit alternatives by combining
  CoreMiner CCDS Stage 1 inverse grinding design (run_optimization) with
  multi-scenario steady-state simulations (run_simulation) and traceable
  calculation memory.
---

# CoreMiner Circuit Design

## Finalidade e Pré-requisitos
Apoiar estudos conceituais e comparação técnica de alternativas de fluxogramas minerais no CoreMiner-Sim.
- **Ferramentas:** MCP `run_optimization`, `create_project`, `run_simulation`, `run_sensitivity_analysis`, `export_project_report`.

## Procedimento
1. **Para circuitos fechados de moagem:** execute `run_optimization` (CCDS Etapa 1) com `bond_wi_kwh_t` tipado por origem `A–E` e analise `mill`, `cyclones`, `specific_energy_kwh_t` vs `bond_check_kwh_t` e `memory`.
2. **Para comparação de alternativas de fluxograma:** construa cada alternativa como um `Project` validado (reutilizando os 55 equipamentos nativos), simule todas no solver oficial (`run_simulation`) e compare em tabela única: $P_{80}$, energia específica, carga circulante, consumo de água, teor/recuperação (quando aplicável), `warnings` e `global_residual_tph`.
3. **Transparência obrigatória:** destaque todas as hipóteses de origem `D`, ausência de custos CAPEX/OPEX no simulador e ausência de validação industrial em planta.
