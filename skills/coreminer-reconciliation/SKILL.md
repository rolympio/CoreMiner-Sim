---
name: coreminer-reconciliation
description: >-
  Checks steady-state mass, water, and species balance closure using the
  official CoreMiner-Sim solver residuals and honestly discloses that weighted
  statistical data reconciliation (BILCO-style) is not yet implemented.
---

# CoreMiner Reconciliation & Mass Balance Check

## Finalidade e Transparência Científica
> **Limitação explícita do CoreMiner-Sim v0.3.0:** a **reconciliação estatística ponderada de dados medidos** (estilo BILCO / multiplicadores de Lagrange sobre campanhas redundantes com desvio padrão) **ainda NÃO está implementada** no núcleo (prevista para a Fase 4). **Nunca** apresente uma simulação fechada ou ajuste ad-hoc como reconciliação estatística formal.

## O Que Está Disponível Hoje
- **Verificação rigorosa de conservação de massa** via `run_simulation`:
  - `global_residual_tph`: diferença máxima absoluta `entradas - saídas` por espécie e água no circuito completo (solver recusa automaticamente com `UnitError` se exceder a tolerância).
  - `unit_residual_tph`: resíduo individual por equipamento.
- **Diagnóstico de inconsistências em dados de entrada:** usar `validate_dataset` e checagens de fechamento manual antes de calibrar.

## Procedimento
1. Informe claramente ao usuário a distinção entre **verificação de balanço de massa do simulador** (disponível) e **reconciliação estatística de dados de planta** (ainda não implementada).
2. Execute `run_simulation` para verificar `global_residual_tph` e `unit_residual_tph`, e `validate_dataset` para inspecionar os dados brutos medidos.
3. Caso o usuário solicite reconciliação estatística de campanha industrial, oriente sobre pré-reconciliação externa antes da calibração Plitt (`coreminer-calibration`).
