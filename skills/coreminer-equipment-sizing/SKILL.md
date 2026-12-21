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

4. Pergunte sempre a origem do Wi (`A–E`); com origem `D` o tamanho do moinho é só ilustrativo. Sem `fast` explícito, `run_optimization` usa o orçamento padrão (8×25); `fast: true` usa o curto (5×8) e o resultado avisa em `budget_notice`.
5. Num circuito de concentração (`synthesize_circuit`, CCDS Etapa 2) o moinho primário vem da Etapa 1 e os de remoagem fazem parte de cada alternativa; a energia reportada é só a de cominuição (flotação, separação magnética e espirais não têm modelo de energia). Com a cinética de exemplo, o P80 de 45 µm do itabirito real não é atingível (cerca de 98,6 µm no teto de 9000 kW): faltam ensaios de moagem com cinética calibrada e Wi medido.

## Limitações
- Dimensionamento preliminar não validado em planta; não dimensiona espessadores/filtros (além de fluxo Kynch), britadores por capacidade volumétrica ou células de flotação por cinética laboratorial calibrada.
