---
name: coreminer-simulation
description: >-
  Executes steady-state mineral processing simulations strictly through the
  official CoreMiner-Sim Wegstein solver (run_simulation / coreminer simulate),
  reporting mass balance residuals, P80, solids %, indicators, and warnings
  without ever fabricating numbers.
---

# CoreMiner Simulation

## Finalidade e Pré-requisitos
Executar simulações reais no solver oficial (`coreminer.project.simulate`) e interpretar resultados com rigor científico.
- **Ferramentas:** MCP `run_simulation` ou CLI `coreminer simulate PROJECT.json --json`.

## Procedimento
1. **Validar antes de rodar** (se o projeto foi editado): `validate_flowsheet`.
2. **Executar o solver oficial:** chame `run_simulation(project)`. Jamais estime ou substitua saídas do solver por cálculo mental do LLM.
3. **Apresentar obrigatoriamente:**
   - Iterações Wegstein e `global_residual_tph` (comprovação de conservação de massa);
   - Produtos finais (`solids_tph`, `water_tph`, `solids_percent`, `p80_um`, `fe_percent`/`sio2_percent`/`fe_recovery_percent` quando presentes);
   - `unit_indicators` relevantes (pressão, potência, $d_{50c}$, $C_v$, `AUF`);
   - Todos os `warnings` e `example_units` (equipamentos ainda com parâmetros demonstrativos);
   - Aviso obrigatório: *"Modelos não validados com dados industriais reais"*.
4. **Tratamento de erro:** se retornar `ConvergenceError` ou `UnitError`, reporte a mensagem exata, o laço fechado ou equipamento causador e sugira diagnósticos sem mascarar o erro.

## Exemplos de Prompts
- *"Simule `circuito.json` no CoreMiner e apresente o balanço de massa, P80 do overflow e todos os alertas hidráulicos."*
- *"Execute o exemplo de minério de ferro e verifique o teor de Fe e SiO₂ no concentrado do filtro."*
