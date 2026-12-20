---
name: coreminer-scientific-research
description: >-
  Looks up verified mathematical models, scientific references, parameter
  units, assumptions, and validity limits implemented in CoreMiner-Sim,
  enforcing A-E data origin classification and citing only verified sources.
---

# CoreMiner Scientific Research

## Finalidade e Pré-requisitos
Apoiar engenheiros e pesquisadores na seleção de modelos e parâmetros literários compatíveis com o CoreMiner-Sim sem inventar referências ou coeficientes.
- **Ferramentas:** MCP `list_equipment_models`, `get_model_parameters` + documentação científica (`docs/models/*.md`, `docs/knowledge/SCIENTIFIC_MODELS.md`, `MATHEMATICAL_EQUATIONS.md`).

## Procedimento
1. Confirme se o equipamento/fenômeno desejado existe nos **55 equipamentos nativos** (`list_equipment_models`).
2. Consulte `get_model_parameters(type_id)` para obter nomes exatos, faixas e unidades de cada parâmetro.
3. Classifique cada parâmetro sugerido na taxonomia `A–E` (`A` medido, `B` comparável, `C` literatura verificada, `D` hipótese/exemplo, `E` desconhecido).
4. Destaque divergências conhecidas entre literatura clássica e implementação (ex.: `PlittCyclone` usa $R_w \approx R_v$ vs `SpeciesPlittCyclone` com $R_f$ exato; `KlimpelFlotation` é CSTR 1ª ordem com $R_\infty$; `KingFlotation` não inclui arraste hidráulico).

## Limitações
- Jamais inventar DOIs, autores ou parâmetros experimentais. Quando um valor vier de `example_params`, marcar explicitamente como **origem D (demonstrativo)**.
