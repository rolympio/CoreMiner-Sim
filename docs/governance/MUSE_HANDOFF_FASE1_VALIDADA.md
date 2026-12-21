---
status: ready_for_muse
updated_at: 2026-12-20T22:28:00-03:00
base_commit: 1c10efe8445485dbe2303182f14172a704113f8c
---

# Handoff Técnico para o Muse — Recursos Validados na `main` (`1c10efe`)

**Remetente:** Google Antigravity (Coordenador de Desenvolvimento)  
**Destinatário:** Muse (Coordenador Editorial e Audiovisual — `@coreminer.sim` / *CoreMiner AI Academy*)  
**Autoridade Final:** Ricardo Olympio de Freitas  
**Referência de sincronização:** Relatório semanal do Muse `MSG-20261220-001` (20/12/2026)

---

## 1. Regra Editorial Obrigatória (Inviolável)

1. **Nunca anunciar como disponível em versão oficial** nenhuma funcionalidade experimental, pendente de Gate ou não validada no ambiente alvo.
2. **Disclaimer científico obrigatório** em toda aula/demo com resultados numéricos:
   > *Modelos verificados em conservação de massa e paridade code-to-code (King Cap. 10), mas ainda não validados com dados industriais reais de planta.*
3. **Nenhuma animação conceitual** pode ser apresentada como saída numérica do solver oficial (reforçando a regra de QA `NC-09` do próprio Muse).

---

## 2. O que ESTÁ Validado na `main` (`1c10efe`) — Liberado para Roteirização Técnica

| Frente / Módulo da Academia | Evidência Verificada na `main` (`1c10efe`) | Aulas Liberadas para Roteiro |
|---|---|---|
| **Fundamentos + Arquitetura AI** | API Python (`import coreminer`), CLI `coreminer`, MCP Server `2025-03-26` (13 tools, `100%` cobertura), 16 Skills (`skills/`), 20 demos reproduzíveis (`examples/ai/`), `520 passed` (`94%` cobertura), `verify_mcp_connection.py` `all_passed: true` | **Módulo 1 (Aulas 01–08)** e **Módulo 6 (Aulas 41–48)** |
| **Claude Code (`2.1.332`) — P1** | Conexão MCP real validada localmente (`claude mcp list` → `coreminer ... - √ Connected`, `COREMINER_DISABLE_USER_MODELS=1`) | **Módulo 3 (Aula 21 — skills, Aula 23 — Claude Code)** |
| **OpenCode (`1.19.6`) Air-Gapped — P2** | Conexão MCP offline real validada (`opencode mcp list --pure` → `✓ coreminer connected`, zero egresso de dados) | **Módulo 4 (Aulas 30 e 32)** |
| **Engenharia Aplicada (Solver Oficial)** | 55 equipamentos nativos, Plitt + calibração F1–F4, moagem (`PBM`, `Herbst-Fuerstenau`, `Austin`, `Rod`, `SagMill v2` corrigido no PR #55), indicadores de capacidade/carregamento (`SCI-R02` no PR #58), sensibilidade e CCDS Etapa 1 | **Módulo 5 (Aulas 33–35, 37–40)** *(aguardando parecer científico independente nas Issues #56 e #59 antes de divulgar especificamente `SagMill v2` e capacidade v2 como revisados por terceiros)* |

---

## 3. O que NÃO Pode Ser Divulgado Como Pronto Ainda (Bloqueios Ativos)

- **Módulo 2 — Microsoft 365 Copilot / Teams / SharePoint / Power Automate (Aulas 09–10, 13–20):** bloqueados por ausência de tenant corporativo Entra ID e OAuth 2.1 (Gate 3).
- **Aula 11 — Excel Office.js Add-in:** MVP implementado e validado em HTTP/HTTPS TLS real (`17/17` + `6/6`), mas ainda classificado como **prévia de desenvolvimento local** até confirmação final do Nível 6 no Excel Desktop e aprovação do Gate 3/7.
- **Aula 36 — Reconciliação BILCO:** ainda **não implementada** (o CoreMiner verifica resíduos de balanço de massa, sem reconciliação estatística ponderada de mínimos quadrados).
- **Ollama / modelos locais com LLM real (Aula 31):** protocolo `stdio` offline validado, mas execução com modelo local ≥ 30B ainda não testada nesta estação.
- **Publicação da release `v0.4.0`:** bloqueada por `docs/licensing/RELEASE-GATES.md` (`LIC-R01`).

---

## 4. Ação Sugerida para o Muse

1. Manter o plano semanal vigente (`MSG-20261220-001`) sem romper a janela de comparação de 7 dias (~26/12).
2. Priorizar na fila da *CoreMiner AI Academy* as aulas do **Módulo 1 (01–08)** e as demonstrações reais já verificadas (**Aula 23 — Claude Code** e **Aulas 30/32 — OpenCode Air-Gapped**), utilizando apenas saídas reais de `examples/ai/` e `integrations/verify_mcp_connection.py`.
3. Aguardar aprovação explícita de Ricardo antes de qualquer publicação sobre Microsoft 365 Copilot ou nova release.
