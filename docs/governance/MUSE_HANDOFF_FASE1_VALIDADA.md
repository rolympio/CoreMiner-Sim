---
status: experimental_script_draft_only
updated_at: 2026-12-21T10:20:00-03:00
base_commit: 1c10efe8445485dbe2303182f14172a704113f8c
---

# Handoff Técnico Experimental para o Muse — Roteirização Interna (NÃO é Release)

**Remetente:** Google Antigravity (Coordenador de Desenvolvimento)  
**Destinatário:** Muse (Coordenador Editorial e Audiovisual — `@coreminer.sim` / *CoreMiner AI Academy*)  
**Autoridade Final:** Ricardo Olympio de Freitas  
**Referência de sincronização:** Relatório semanal do Muse `MSG-20261220-001` (20/12/2026)

> **Escopo estritamente experimental:** Este documento serve **exclusivamente para roteirização técnica interna e planejamento experimental**. Os PRs #51, #53, #55, #57 e #58 foram incorporados à `main` antes dos pareceres finais de Gate (`DEC-20261220-MERGES-ANTECIPADOS`) e todos os pareceres do consultor ChatGPT em `2026-12-21` permanecem em **`AGUARDANDO EVIDÊNCIAS`**. **Nenhuma publicação pública como release oficial, homologação ou aprovação de Gate 7 está autorizada.**

---

## 1. Regras Editoriais Obrigatórias (Invioláveis)

1. **Não anunciar release ou homologação:** a release pública continua bloqueada por `docs/licensing/RELEASE-GATES.md` (`LIC-R01`) e pelos Gates pendentes (`#52`, `#54`, `#56`, `#59`).
2. **Disclaimer científico obrigatório** em qualquer roteiro ou demonstração com saídas numéricas:
   > *Modelos verificados em conservação de massa e paridade code-to-code (King Cap. 10), mas ainda não validados com dados industriais reais de planta.*
3. **Nenhuma animação conceitual** pode ser apresentada como saída numérica do solver oficial (reforçando a regra de QA `NC-09` do próprio Muse).

---

## 2. Estado Técnico Objetivo na `main` (`1c10efe`) — Apenas para Roteirização Experimental

| Frente / Módulo da Academia | Evidência Técnica Local Verificada | Limite Explícito (NÃO exagerar em roteiro) |
|---|---|---|
| **Fundamentos + Arquitetura AI (Módulo 1 / Módulo 6)** | API Python (`import coreminer`), CLI `coreminer`, MCP Server `2025-03-26` (13 tools, `100%` cobertura), 16 Skills (`skills/`), 20 demos locais (`examples/ai/`), `520 passed` (`94%` cobertura), `verify_mcp_connection.py` `all_passed: true` | Gates 1 e 2 ainda em **`AGUARDANDO EVIDÊNCIAS`** (Issue #54); não apresentar como plataforma homologada em produção. |
| **Claude Code `2.1.332` (Aula 21 / 23)** | Conexão MCP `stdio` verificada (`claude mcp list` → `coreminer ... - √ Connected`, `COREMINER_DISABLE_USER_MODELS=1`) | **Apenas handshake/conexão MCP verificado** — não houve teste de execução autônoma de ferramentas por LLM. |
| **OpenCode `1.19.6` (Aula 30 / 32)** | Conexão MCP `stdio` verificada (`opencode mcp list --pure` → `✓ coreminer connected`) | **Apenas conexão MCP verificada** — não houve teste de execução por LLM nem comprovação de isolamento *air-gap* completo do host. |
| **Engenharia Aplicada (Módulo 5 — Aulas 33–35, 37–40)** | 55 equipamentos nativos, Plitt + calibração F1–F4, moagem e CCDS Etapa 1 | `SagMill v2` (Issue #56) e indicadores de capacidade v2 (Issue #59) aguardam evidências adicionais do consultor — **não divulgar como revisados/aprovados por terceiros**. |

---

## 3. O que Continua Estritamente Bloqueado para Qualquer Divulgação

- **Módulo 2 — Microsoft 365 Copilot / Teams / SharePoint / Power Automate (Aulas 09–10, 13–20):** bloqueados (sem tenant corporativo Entra ID e OAuth 2.1 — Gate 3).
- **Aula 11 — Excel Office.js Add-in:** **Nível 6 `PENDENTE`** (não há comprovação verificável de execução Office.js dentro do Excel Desktop).
- **Aula 36 — Reconciliação BILCO:** **inexistente** no software atual (há apenas cálculo de resíduos de balanço de massa).
- **Aula 31 — Ollama / modelos locais com LLM real:** não testado nesta estação (nenhum mínimo de parâmetros/contexto demonstrado em benchmark no repositório).
- **Publicação da release `v0.4.0`:** bloqueada por `docs/licensing/RELEASE-GATES.md` (`LIC-R01`).

---

## 4. Ação Sugerida para o Muse

1. Manter o plano semanal vigente (`MSG-20261220-001`) sem romper a janela de comparação de 7 dias (~26/12).
2. Utilizar este documento apenas para **rascunhos internos de roteiro experimental** (Módulo 1 conceitual), sem anunciar recursos pendentes de Gate nem publicar qualquer comunicado de release antes de aprovação formal de Ricardo e conclusão do Gate 7.
