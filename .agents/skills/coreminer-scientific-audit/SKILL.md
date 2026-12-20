---
name: coreminer-scientific-audit
description: >-
  [INTERNAL DEV SKILL] Audits scientific models, equations, units, validity
  domains, physical warnings, and literature-vs-code divergences in
  CoreMiner-Sim. Use when reviewing new or existing equipment models,
  calibration routines, or CCDS equations before approval.
---

# CoreMiner Scientific Audit (`[INTERNAL DEV SKILL]`)

> **Escopo:** Skill interna de engenharia/auditoria do repositório (não distribuir a usuários finais).

## Procedimento

1. **Carregar contexto mínimo:** leia `docs/knowledge/SCIENTIFIC_MODELS.md`, `MATHEMATICAL_EQUATIONS.md` e o arquivo correspondente em `docs/models/*.md`.
2. **Confrontar código vs. literatura:** inspecione `_calculate()`, `Params`, `indicators()` e `warnings()` do equipamento alvo em `src/coreminer/equipments/` ou `src/coreminer/design/`.
3. **Verificar invariantes obrigatórios:**
   - Conservação estrita de massa por espécie e de água (`residual < 1e-9 t/h`);
   - Dimensionalidade consistente (unidades explícitas no nome e em `json_schema_extra["unit"]`);
   - Limites físicos e avisos quando fora de faixa (ex.: pressão, *roping*, $P_{80}$, sobrecarga Kynch);
   - Ausência de parâmetros declarados mas inertes ou constantes *hardcoded* não documentadas;
   - Classificação explícita da fonte (`conferida`, `parcial`, `não consultada`) e origem de dados (`A–E`).
4. **Classificar maturidade:** `implementada`, `parcial`, `experimental`, `planejada` ou `inexistente` — **jamais** rotular verificação *code-to-code* como validação industrial.
5. **Emitir parecer com arquivo:linha** e atualizar `docs/knowledge/KNOWN_LIMITATIONS.md` se houver achados.
