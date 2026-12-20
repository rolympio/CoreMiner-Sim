---
name: coreminer-calibration
description: >-
  Calibrates Plitt hydrocyclone factors F1-F4 (d50, split, sharpness, and
  optional pressure) for PlittCyclone or CycloneBattery using measured
  underflow PSD and water split via CoreMiner's official least-squares routine.
---

# CoreMiner Calibration

## Finalidade e Pré-requisitos
Ajustar fatores multiplicativos F1–F4 de hidrociclones Plitt usando dados medidos de laboratório/planta.
- **Ferramentas:** MCP `run_calibration` ou CLI `coreminer calibrate`.
- **Requisitos no `Project`:** unidade do tipo `grinding.plitt_cyclone` ou `classification.cyclone_battery`, mais `measurements` contendo a curva `% passante` medida na porta `underflow` (mesmo tamanho de `apertures_um`, estritamente não crescente).

## Procedimento
1. Confirme que os dados medidos estão validados (`validate_dataset`) e previamente reconciliados.
2. Execute `run_calibration(project, unit_id, water_to_underflow, pressure_kpa?)`.
3. Reporte `rms_before_percent` → `rms_after_percent`, os fatores ajustados `F1–F4` e qualquer `warning` (fatores fora de `[0.2, 5.0]` sinalizam baixa plausibilidade física).
4. **Atenção em circuito fechado:** a calibração opera em **circuito aberto** usando a alimentação calculada antes do ajuste; aplique os fatores ajustados no projeto e **re-simule** com `run_simulation` para verificar convergência e aderência em malha fechada.

## Limitações
- Mínimos quadrados não ponderados sem estimativa de matriz de covariância/incerteza e sem calibração nativa para outros equipamentos (moinhos, britadores, flotação).
