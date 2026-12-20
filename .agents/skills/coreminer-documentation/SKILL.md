---
name: coreminer-documentation
description: >-
  [INTERNAL DEV SKILL] Maintains CoreMiner-Sim documentation, docs/knowledge/,
  docs/models/, web/src/help.ts, and Central de Ajuda without introducing drift
  or unverified claims. Use when updating documentation, adding guides, or
  syncing catalog docs after code changes.
---

# CoreMiner Documentation (`[INTERNAL DEV SKILL]`)

> **Escopo:** Skill interna de documentação técnica (não distribuir a usuários finais).

## Padrões Editoriais e Anti-Drift

1. **Idioma e tom:** português brasileiro claro, técnico, objetivo e sem hype; honestidade científica explícita (sempre distinguir parâmetros demonstrativos de validação em planta).
2. **Metadados obrigatórios em `docs/knowledge/`:** manter frontmatter com `status`, `audit_date`, `reference_commit` e `package_version`.
3. **Não substituir documentação histórica sem justificativa:** ao reconciliar `README.md`, `ARCHITECTURE.md` (raiz) ou `docs/importacao-excel.md`, justifique o diff no PR e valide contra o código real (`src/coreminer/`).
4. **Proibições de auditoria da Central de Ajuda (`central-de-ajuda/tools/testar-site.mjs`):** nunca mencionar concorrentes proibidos (ex.: `modsim`) ou caminhos locais privados nos textos voltados ao usuário final.
5. **Verificações automáticas:** executar `uv run pytest tests/test_help.py tests/test_icons.py` e validar paridade com `load_equipment_types()`.
