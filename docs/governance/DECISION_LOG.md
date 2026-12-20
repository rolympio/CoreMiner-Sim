---
status: active
effective_date: 2026-12-20
---

# Registro Permanente de Decisões (`DECISION_LOG.md`)

> O GitHub é a fonte principal de verdade para decisões técnicas. Decisões originadas no Google Drive são registradas aqui com referência cruzada para manter rastreabilidade única.

| ID | Data | Assunto | Decisão | Responsável | Referências (GitHub / Drive / Commit) | Status |
|---|---|---|---|---|---|---|
| `DEC-20261208-M10` | 2026-12-08 | Encerramento da autonomia automática na etapa M10 | Etapas M0–M10 concluídas; voltar a solicitar confirmação explícita do mantenedor antes de merges/releases. | Ricardo Olympio de Freitas | `CLAUDE.md:11` | Vigente |
| `DEC-20261219-DRIVE` | 2026-12-19 | Protocolo permanente Muse ↔ ChatGPT no Google Drive | Aprovada pasta oficial `1dUP7encbm3pKJLI0qYwxzdhqVID_BMU5` (8 pastas), sem links públicos, sem alteração de permissões e sem pastas duplicadas. | Ricardo Olympio de Freitas | Drive `07 - Decisoes e Aprovacoes/PROTOCOLO-COMUNICACAO-DRIVE.md` (`1TPvT_h8cQzD9X4dSz4nffBv7MsxnXNMW`) | Vigente |
| `DEC-20261219-IDENTIDADE` | 2026-12-19 | Identidade visual oficial CoreMiner | Aprovada arte `CoreMiner-identidade-oficial.png` (Instagram `@coreminer.sim`, `CoreMiner \| Engenharia Mineral`); propostas anteriores A/B/C rejeitadas e arquivadas. | Ricardo Olympio de Freitas (via parecer ChatGPT) | Drive `02 - Consultor para Muse/2026-12-19_CHATGPT_MUSE_IDENTIDADE_VISUAL.md` (`1IdGBofdHgUZYj7y13__JJQkVlg9XC5pQ`) | Aprovado |
| `DEC-20261219-GATES-LIC` | 2026-12-19 | Critérios de publicação AGPL-3.0-only Community vs. Comercial | Removida revisão jurídica obrigatória apenas da edição Community (sem constituir parecer jurídico); mantida obrigatória para licença comercial e CLA; transição permanece bloqueada até cumprimento dos demais gates. | Ricardo Olympio de Freitas | GitHub PR #49 (`6469e75`), `docs/licensing/RELEASE-GATES.md` | Vigente (Release bloqueada) |
| `DEC-20261220-FASE0` | 2026-12-20 | Base de conhecimento permanente, regras e skills da Fase Zero | Criados 15 documentos em `docs/knowledge/`, `AGENTS.md`, `GEMINI.md`, 4 regras em `.agents/rules/`, skill `coreminer-project-expert` e 9 skills internas em branch dedicada; prova de 15 questões aprovada com 9,90/10 por auditoria independente. | Google Antigravity (aguardando Gate 0 ChatGPT + Ricardo) | Branch `docs/fase0-imersao-cientifica`, commit `37133f8`, PR #51, Issue #52, `docs/adr/ADR-001` | Em revisão (Gate 0) |
| `DEC-20261220-GOV` | 2026-12-20 | Implantação da Governança Multi-Agente (GitHub + Drive) | Criadas 16 labels no GitHub, estrutura `docs/governance/`, `docs/adr/`, skills `coreminer-agent-governance` e `coreminer-consultant-communication` e abertura do teste real de comunicação com o ChatGPT. | Google Antigravity (autorizado pelo Prompt Master; revisão do consultor pendente) | Branch `docs/fase0-imersao-cientifica`, commit `886d2a2`, PR #51, Issue #52, `docs/adr/ADR-002` | Em verificação |
