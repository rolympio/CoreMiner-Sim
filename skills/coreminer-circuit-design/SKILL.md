---
name: coreminer-circuit-design
description: >-
  Proposes and compares mineral processing circuit alternatives by combining
  CoreMiner CCDS Stage 1 inverse grinding design (run_optimization), CCDS
  Stage 2 iron ore concentration circuit synthesis (synthesize_circuit,
  list_topology_rules) and multi-scenario steady-state simulations
  (run_simulation) with traceable calculation memory.
---

# CoreMiner Circuit Design

## Finalidade e Pré-requisitos
Apoiar estudos conceituais e comparação técnica de alternativas de fluxogramas minerais no CoreMiner-Sim.
- **Ferramentas:** MCP `run_optimization`, `synthesize_circuit`, `list_topology_rules`, `create_project`, `run_simulation`, `run_sensitivity_analysis`, `export_project_report`; CLI `coreminer optimize` e `coreminer synthesize <pedido.json> [--out]`.

## Procedimento
1. **Para circuitos fechados de moagem:** execute `run_optimization` (CCDS Etapa 1) com `bond_wi_kwh_t` tipado por origem `A–E` e analise `mill`, `cyclones`, `specific_energy_kwh_t` vs `bond_check_kwh_t` e `memory`. Sem `fast` explícito roda o orçamento padrão (8×25); `fast: true` roda o curto (5×8) e o resultado diz isso em `budget_notice`.
2. **Para circuitos de concentração de ferro (CCDS Etapa 2):**
   1. **Pergunte a origem do Wi** (`bond_wi_kwh_t.origin`, `A–E`) antes de rodar; se o usuário não souber, registre origem `D` e diga que o resultado depende dela.
   2. Colete malha, espécies com `fe_percent` e `sio2_percent` (só Fe e SiO₂; exatamente 2 espécies; malha de no máximo 20 aberturas, acima disso o pedido é recusado), alimentação por classe, `% sólidos`, `min_fe_percent`, `max_sio2_percent`, `product_p80_um` e, se houver, `min_fe_recovery_percent` e tecnologias proibidas.
   3. Use `list_topology_rules` para explicar quais circuitos a gramática gera (deslamagem, pré-concentração magnética ou espiral, flotação reversa com cleaners, scavengers e remoagem).
   4. Execute `synthesize_circuit`. Por padrão `fast: true` (moagem 4×3 e 10 avaliações nominais por candidato, no mínimo uma população da evolução diferencial); `fast: false` usa o orçamento padrão (8×25), mas a moagem sozinha pode levar 60–110 s e sobra pouco tempo para candidatos. O servidor MCP reduz `time_budget_s` a no máximo 120 s, `max_candidates` a no máximo 40 e `evaluations_per_candidate` a no máximo 100 (10 no modo rápido) e informa em `result.experimental` e em `memory.mcp_caps`; `stopped_by` diz se um teto interrompeu a busca. Uma chamada viável pode levar cerca de 2 minutos (o tempo da moagem conta no teto, mas o teto só é verificado entre candidatos, então a moagem e o candidato em curso terminam); a rejeição precoce leva segundos. Se o cliente tiver timeout de 60 s, reduza `time_budget_s` (por exemplo 30 s). **Reprodutibilidade:** mesma entrada e mesma semente só dão o mesmo resultado quando `stopped_by` não é `time`; com corte por tempo o conjunto avaliado depende da carga da máquina, e como os circuitos simples são avaliados primeiro o corte deixa de fora limpadoras, scavengers e remoagens e enviesa o ranking a favor dos simples. Diga isso ao usuário e não compare duas execuções cortadas por tempo.
   5. Se `status` for `infeasible_request` (por exemplo Fe pedido acima do teor da espécie mais rica), mostre o `diagnosis` e não tente "ajustar" a especificação por conta própria.
   6. Apresente as alternativas como **ranking comparativo** (ordem relativa entre candidatos do mesmo modelo, com a fronteira `pareto_ids`), nunca como previsão de planta. Mostre também os `rejected` com o motivo.
   7. **Energia:** só a de cominuição (`comminution_energy_kwh_t`); flotação, separação magnética e espirais não têm modelo de energia no CoreMiner, e isso deve ser dito.
   8. **Hipóteses de origem D:** explique que os parâmetros de exemplo (cinética de moagem HF, seletividade da flotação, recuperação magnética e das espirais, limites de estágios) são demonstrativos; recuperações perto de 100 % refletem esse otimismo, não uma planta.
   9. **Limite conhecido:** com a cinética de moagem de exemplo, o P80 de 45 µm do caso real de itabirito **não é atingível** (a Etapa 1 chega a cerca de 98,6 µm no teto de 9000 kW), então o pedido real termina em `no_feasible` por moagem. Para avaliar esse caso faltam dados: ensaios de moagem com cinética calibrada (funções seleção e quebra, ou moinho piloto), Wi medido (origem A ou B) e ensaios de flotação e de separação do próprio minério.
3. **Para comparação de alternativas de fluxograma:** construa cada alternativa como um `Project` validado (reutilizando os 55 equipamentos nativos), simule todas no solver oficial (`run_simulation`) e compare em tabela única: $P_{80}$, energia específica, carga circulante, consumo de água, teor/recuperação (quando aplicável), `warnings` e `global_residual_tph`.
4. **Transparência obrigatória:** destaque todas as hipóteses de origem `D`, ausência de custos CAPEX/OPEX no simulador e ausência de validação industrial em planta. Nunca prometa que o resultado foi ou será validado: repita o aviso "Estimativa preliminar de engenharia; não validada com dados de planta."
