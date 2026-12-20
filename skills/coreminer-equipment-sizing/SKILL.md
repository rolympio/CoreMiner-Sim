---
name: coreminer-equipment-sizing
description: >-
  Assists preliminary sizing of closed-circuit ball mills (Bond/Austin 1990
  Eq. 6) and Plitt hydrocyclone batteries (50-150 kPa + spare unit) via
  CoreMiner CCDS Stage 1 while declaring all D-origin design hypotheses.
---

# CoreMiner Equipment Sizing

## Finalidade e Pré-requisitos
Dimensionamento preliminar de moinho de bolas e bateria de hidrociclones em circuito fechado de moagem usando o CCDS Etapa 1.
- **Ferramentas:** MCP `run_optimization` ou CLI `coreminer optimize`.

## Procedimento
1. Colete vazão de sólidos, curva granulométrica da alimentação, densidade das espécies, `% sólidos`, `bond_wi_kwh_t` (com origem `A–E`) e `target_p80_um`.
2. Execute `run_optimization` e reporte `mill` (`diameter_m`, `length_m`, `absorbed_power_kw`, `n_mills`) e `cyclones` (`n_units`, `n_spare`, `pressure_kpa`, `d50c_um`, dimensões geométricas).
3. Declare explicitamente todas as hipóteses de origem `D`: $L/D=1{,}5$, $J=0{,}35$, $\phi_c=0{,}75$, $\rho_b=7{,}8\text{ t/m}^3$, $D_{\max}=6{,}0\text{ m}$, proporções geométricas fixas do ciclone e cinética HF demonstrativa.

## Limitações
- Dimensionamento preliminar não validado em planta; não dimensiona espessadores/filtros (além de fluxo Kynch), britadores por capacidade volumétrica ou células de flotação por cinética laboratorial calibrada.
