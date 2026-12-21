---
name: coreminer-optimization
description: >-
  Runs closed-circuit grinding inverse design and energy optimization using
  CoreMiner CCDS Stage 1 (run_optimization / coreminer optimize) and 1D
  parametric sweeps (run_sensitivity_analysis), reporting auditable calculation
  memory and A-E data origins.
---

# CoreMiner Optimization

## Finalidade e Pré-requisitos
Otimizar circuitos de moagem fechada (minimização de energia específica para um $P_{80}$ alvo com limite de carga circulante e confirmação hidráulica em bateria Plitt) ou varrer variáveis operacionais via solver oficial.
- **Ferramentas:** MCP `run_optimization`, `run_sensitivity_analysis` ou CLI `coreminer optimize` / `coreminer sensitivity`.

## Procedimento
1. **Definir entradas com origem explícita (`A–E`):** `apertures_um`, `species`, `feed_solids_tph`, `feed_solids_percent`, `bond_wi_kwh_t: {value, origin}`, `target_p80_um`, `max_circulating_load_percent` (padrão `400%`, origem D) e `search_method` (`differential_evolution`, `direct`, `shgo`, `dual_annealing`, `bayesian`).
2. **Orçamento:** sem `fast` explícito o MCP usa o orçamento padrão (`8×25`, 624 avaliações, ~20–30 s em `direct`/`differential_evolution`, ~230 s em `bayesian`); `fast: true` (`5×8`, ~6 s) serve só para exploração interativa, e o resultado avisa em `budget_notice`.
3. **Reportar integralmente:** `status` (`ok`/`infeasible`/`no_grinding_needed`), `achieved_p80_um`, `specific_energy_kwh_t` vs `bond_check_kwh_t`, `circulating_load_percent`, dimensões do moinho, bateria de ciclones, `diagnosis` (se inviável) e todas as notas `experimental` e `missing_data` da `memory`.

## Limitações Científicas Obrigatórias
- CCDS Etapa 1 cobre **exclusivamente** topologia fixa de moagem fechada (`HerbstFuerstenauMill` + `CycloneBattery`); a cinética HF usa parâmetros demonstrativos (origem D) independentes de `bond_wi_kwh_t`.
- O CoreMiner **não** possui modelos de CAPEX, OPEX ou custo de reagentes; não invente economia financeira.
