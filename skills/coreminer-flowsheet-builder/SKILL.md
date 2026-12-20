---
name: coreminer-flowsheet-builder
description: >-
  Constructs valid CoreMiner-Sim flowsheet Project JSON definitions from
  natural language and process specs using the 55 native equipment models,
  checking exact port names, unit conventions, and JSON Schemas without
  inventing parameters.
---

# CoreMiner Flowsheet Builder

## Finalidade e Pré-requisitos
Traduzir descrições em linguagem natural de circuitos minerais para um `Project` JSON válido (`format_version: 1`).
- **Ferramentas:** MCP `list_equipment_models`, `get_model_parameters`, `create_project`, `validate_flowsheet` ou CLI `coreminer equipment` / `coreminer init`.

## Procedimento
1. **Consultar catálogo real:** chame `list_equipment_models` para escolher `type_id`s existentes (55 nativos; nunca inventar tipos).
2. **Inspecionar portas e unidades:** chame `get_model_parameters(type_id, n_classes)` para confirmar nomes exatos de `inputs`/`outputs` (ex.: `core.mixer` usa `first`, `second`, `input_3..input_6`) e unidades (`_cm` em `PlittCyclone` vs `_m` em `SpeciesPlittCyclone`).
3. **Respeitar regras topológicas:**
   - Uma saída admite no máximo **1 conexão** (use `core.splitter` para dividir fluxo);
   - Toda porta de entrada deve ter exatamente **1 conexão** ou **1 alimentação** (`feeds`);
   - `apertures_um` sempre em `µm`, estritamente decrescente ($\ge 2$ valores), gerando `n_classes = len(apertures_um) + 1`.
4. **Transparência de parâmetros:** quando usar `example_params`, informe explicitamente ao usuário que são valores demonstrativos (origem `D`, não calibrados).
5. **Validar:** execute `validate_flowsheet(project)` antes de devolver ou simular.

## Exemplos de Prompts
- *"Monte um circuito fechado de moagem com moinho Herbst-Fuerstenau e bateria de 4 hidrociclones Plitt para 300 t/h de minério de ferro."*
- *"Crie um fluxograma com britador cônico CSS, peneira Karra e retorno do oversize."*

## Limitações
- Modelos inexistentes no CoreMiner (ex.: lixiviação, forno de queima, separador a ar, liberação 3D) devem ser informados como **indisponíveis** em vez de improvisados.
