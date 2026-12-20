---
name: coreminer-agent-governance
description: >-
  [INTERNAL DEV SKILL] Guides multi-agent governance in CoreMiner-Sim across
  GitHub and Google Drive: authority matrix, Gates 0-7, PR preparation, ADR and
  decision logging, Muse notifications, loop prevention, and escalation to the
  maintainer. Use whenever opening issues/PRs, checking gates, recording
  decisions, or coordinating between Antigravity, ChatGPT, Muse, and Ricardo.
---

# CoreMiner Multi-Agent Governance (`[INTERNAL DEV SKILL]`)

> **Escopo:** Skill interna de coordenação e governança do projeto (não distribuir a usuários finais). Padrão portável `agentskills.io` — ver [resources/PORTABILITY.md](./resources/PORTABILITY.md).

## 1. Autoridade e Fontes de Verdade

- **Autoridade final:** Ricardo Olympio de Freitas (`docs/governance/APPROVAL_MATRIX.md`).
- **Fonte técnica primária:** GitHub (`rolympio/CoreMiner-Sim`) — issues, PRs, Gates 0–7, `docs/governance/`, `docs/adr/`, `docs/knowledge/`.
- **Canal complementar preservado:** Google Drive (pasta privada *"CoreMiner - Muse e Consultoria"*, configurada localmente via `COREMINER_DRIVE_ROOT_ID`, 8 pastas preservadas + avaliação das pastas `09`/`10`/`11` para Microsoft 365 Copilot) — relatórios extensos, vídeos, identidade visual (`CoreMiner-identidade-oficial.png`) e operação do Muse. **Nunca expor IDs privados em docs públicos, nunca criar pastas redundantes e nunca alterar permissões.**
- **Identidade autenticada vs. declarada:** quando múltiplos agentes operam sob a mesma conta GitHub (`rolympio`), registrar explicitamente o remetente declarado no cabeçalho e deduplicar por `(request_id, commit_sha, message_type)` (permitindo `ACK` e `REVIEW` no mesmo SHA).

## 2. Roteamento Progressivo (`docs/governance/`)

- Papéis e limites: `docs/governance/AGENT_RESPONSIBILITIES.md`, `APPROVAL_MATRIX.md`
- Protocolo GitHub/Drive e prevenção de loops: `docs/governance/COMMUNICATION_PROTOCOL.md`, `state/processed_messages.json`
- Fluxo de 20 etapas, Gates 0–7 e pacote de PR: `docs/governance/REVIEW_POLICY.md`
- Decisões, riscos e status vivo: `docs/governance/DECISION_LOG.md`, `RISK_REGISTER.md`, `PROJECT_STATUS.md`, `docs/adr/`
- Automação opcional OpenAI (proposta não contratada): `docs/governance/OPENAI_AUTOMATION_PROPOSAL.md`

## 3. Procedimentos Essenciais

1. **Início de sessão / pré-etapa crítica:** checar issues abertas com `consultor:*` e `mantenedor:decisao` via `gh issue list -R rolympio/CoreMiner-Sim --state open` e PRs abertos via `gh pr list`.
2. **Antes de mudanças críticas** (equações, solver, otimização, calibração, segurança, auth, API pública, MCP, M365, licença, distribuição): confirmar o Gate aplicável (`0–7`) e ativar `coreminer-consultant-communication` para solicitar revisão ao ChatGPT.
3. **Sem autoaprovação:** nunca aprovar sozinho alteração crítica própria; nunca simular resposta do ChatGPT; ausência de resposta ≠ aprovação.
4. **Preparação de Pull Request:** incluir diff, contexto/ADR, testes executados, resultados numéricos antes→depois, evidências, riscos e procedimento de rollback. Vincular revisão ao commit SHA exato.
5. **Registro de decisões:** atualizar `DECISION_LOG.md`, `PROJECT_STATUS.md` e criar ADR em `docs/adr/ADR-NNN-*.md` para decisões arquiteturais.
6. **Comunicação ao Muse:** apenas para entregas **validadas** com impacto educacional/audiovisual/institucional — abrir ou comentar issue com label `agente:muse` e referenciar artefatos na pasta Drive correspondente (`03`, `06` ou `07`).
7. **Divergências e bloqueios:** após 3 rodadas de `CORREÇÕES OBRIGATÓRIAS` sem convergência ou em temas exclusivos de Ricardo (despesas, licença, estratégia, segurança crítica), aplicar `consultor:bloqueado` + `mantenedor:decisao` e escalar imediatamente.
8. **Prevenção de loops:** registrar todo `request_id` e `comment_id` processado em `docs/governance/state/processed_messages.json`; nunca responder a comentários próprios.

Consulte o checklist operacional rápido em [references/gates-and-pr-checklist.md](./references/gates-and-pr-checklist.md).
