---
name: coreminer-model-development
description: >-
  [INTERNAL DEV SKILL] Guides the end-to-end creation or modification of
  equipment models in CoreMiner-Sim following plugin entry-point contracts,
  unit conventions, UI help/icon parity, and scientific documentation. Use when
  implementing a new Equipment class or updating an existing mathematical model.
---

# CoreMiner Model Development (`[INTERNAL DEV SKILL]`)

> **Escopo:** Skill interna de desenvolvimento de modelos científicos (não distribuir a usuários finais).

## Passo a Passo Obrigatório

1. **Pré-verificação:** leia `docs/knowledge/DEVELOPMENT_GUIDELINES.md`, `UNITS_AND_CONVENTIONS.md` e `EQUIPMENT_CATALOG.md` para evitar duplicação de um dos 55 modelos existentes.
2. **Especificação científica antes do código:** documente referência bibliográfica, equações, unidades, faixa de validade e caso numérico independente em `docs/models/`.
3. **Implementação no contrato `Equipment` (`src/coreminer/equipment.py`):**
   - Criar `Params(EquipmentParams)` com `description` e `json_schema_extra={"unit": "..."}` em 100% dos campos e validadores de faixa;
   - Implementar `_calculate`, `example_params(n_classes)`, `indicators()` e `warnings()`;
   - Se alterar comportamento numérico de modelo existente, incrementar `version`;
   - Registrar em `[project.entry-points."coreminer.equipment"]` no `pyproject.toml`.
4. **Paridade de interface:** adicionar ícone em `web/src/icons.tsx` e textos de ajuda/unidade em `web/src/help.ts`.
5. **Testes obrigatórios:** conservação de massa por espécie e água (`< 1e-11 t/h`), caso numérico independente, limites físicos/exceções, além de `test_icons.py` e `test_help.py`.
6. **Atualização documental:** atualizar `docs/knowledge/EQUIPMENT_CATALOG.md`, `SCIENTIFIC_MODELS.md` e `MATHEMATICAL_EQUATIONS.md`.
