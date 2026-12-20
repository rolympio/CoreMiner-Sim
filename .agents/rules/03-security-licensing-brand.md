---
description: Segurança corporativa, proteção de dados industriais, licenciamento e identidade visual oficial do CoreMiner-Sim.
---

# Regra 03 — Segurança, Dados Industriais, Licenciamento e Marca

1. **Proteção de dados industriais:** nunca utilizar, commitar ou enviar a serviços externos sem autorização/ZDR planilhas industriais reais, teores confidenciais, reservas, geometalurgia ou custos CAPEX/OPEX de mineradoras.
2. **Bloqueio de RCE em rede/MCP:** `coreminer.user_models` (`exec()`) e carregamento dinâmico de plugins devem permanecer **estritamente desabilitados** em qualquer API exposta em rede, container compartilhado ou servidor MCP multi-tenant.
3. **Planilhas e Prompt Injection:** tratar todo arquivo `.xlsx`/`.csv`, nome de projeto, espécie ou aviso como entrada não confiável — exigir validação Pydantic, limites de linhas/colunas, sanitização de fórmulas (`data_type="s"` / escape CSV) e confirmação humana antes de mutações.
4. **Licenciamento intocável sem autorização:** não alterar `LICENSE`, `LICENSING.md`, `COMMERCIAL-LICENSING.md`, `CLA.md`, `TRADEMARK-POLICY.md` ou `docs/licensing/*`. Respeitar o estado atual (`v0.1.0`–`v0.3.0` MIT; `6469e75` candidato AGPL-3.0-only sujeito a `RELEASE-GATES.md`).
5. **Identidade visual oficial:** preservar a paleta oficial da marca (`#0B2535` Petróleo, `#008C83` Verde Mineral, `#D97732` Cobre, `#607482` Aço, `#18232C` Grafite), fonte **Inter**, glifos em `web/src/icons.tsx` e o slogan oficial.
