---
name: coreminer-security-review
description: >-
  [INTERNAL DEV SKILL] Audits CoreMiner-Sim code, spreadsheet parsers, API
  endpoints, MCP servers, and AI integrations against corporate mining security
  requirements (RCE prevention, zip-bomb/XXE/formula injection, prompt
  injection, Entra ID auth, ZDR, and supply-chain hygiene). Use before exposing
  any CoreMiner endpoint, parser, or AI adapter.
---

# CoreMiner Security Review (`[INTERNAL DEV SKILL]`)

> **Escopo:** Skill interna de revisão de segurança corporativa (não distribuir a usuários finais).

## Checklist Obrigatório (Referência: `docs/knowledge/SECURITY_REQUIREMENTS.md`)

1. **Bloqueio de RCE:** confirmar que `user_models.py` (`exec()`) e carregamento dinâmico de plugins estão **desabilitados** em qualquer modo servidor/rede/MCP.
2. **Parsers de Planilhas (`openpyxl`/CSV):**
   - Limite de bytes (`<= 2 MB`), limite rígido de `max_row`/`max_col` + fechamento do workbook (`book.close()`) contra *zip-bomb* / OOM;
   - `defusedxml` ativo e testado contra XXE (inclusive no `.exe` PyInstaller);
   - Sanitização contra Formula/CSV Injection (`cell.data_type = "s"` em `.xlsx`, inclusive `template.py`; escape de `=`, `+`, `-`, `@`, `\t`, `\r` e espaços iniciais em `.csv`).
3. **Defesa contra Indirect Prompt Injection:** validar toda entrada via Pydantic (`extra="forbid"`, `allow_inf_nan=False`), delimitar dados não confiáveis em retornos MCP e exigir confirmação humana (*Human-in-the-Loop*) antes de mutações ou exportações.
4. **Rede, IAM e DoS:** em deploys corporativos/M365 Copilot exigir Microsoft Entra ID (OAuth 2.0 / OBO / NAA), RBAC, isolamento por tenant, filas assíncronas com timeout para `/api/design/grinding`, rate-limiting e trilha de auditoria SIEM sem logar teores/massas sensíveis.
5. **Cadeia de Suprimentos:** executar `ruff check` (regras `S`), `pip-audit`, `npm audit`, revisar pinning de Actions e status de assinatura digital Windows.
