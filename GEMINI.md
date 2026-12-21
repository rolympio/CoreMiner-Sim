---
description: Regras permanentes de workspace do CoreMiner-Sim para Antigravity e Gemini CLI.
---

# CoreMiner-Sim — Instruções de Workspace (`GEMINI.md`)

Este workspace segue integralmente as regras permanentes definidas em [AGENTS.md](./AGENTS.md) e detalhadas em `.agents/rules/`.

## Carregamento Obrigatório de Contexto

1. **Antes de propor alterações técnicas, científicas ou de integração com IA**, ative a skill `coreminer-project-expert` (`.agents/skills/coreminer-project-expert/SKILL.md`) e consulte apenas os documentos relevantes em `docs/knowledge/` (carregamento progressivo). Para issues, PRs, Gates 0–7 e comunicação com ChatGPT/Muse, ative `coreminer-agent-governance` e `coreminer-consultant-communication` (`docs/governance/`).
2. **Não confie em documentos legados da raiz sem conferir o código:** `ARCHITECTURE.md` (raiz), `CLAUDE.md`, `README.md` e `docs/importacao-excel.md` possuem *drift* conhecido frente ao commit `6469e75` (55 equipamentos nativos + CCDS Etapa 1 + Planilha-modelo/Minha planilha já implementados). Em caso de divergência, prevalece `src/coreminer/` e `docs/knowledge/`.
3. **Diferencie skills internas vs. skills de usuário:** as skills em `.agents/skills/coreminer-*` são **ferramentas internas de desenvolvimento e auditoria**, não plugins de distribuição final ao usuário (Microsoft 365 Copilot requer adaptador OpenAPI/MCP Streamable HTTP).

## Pontos Críticos de Execução (Windows)

- Use `uv run ruff check`, `uv run mypy` e `uv run pytest` para validar o núcleo Python.
- Execute comandos `npm test` / `npm run lint` com `Set-Location` dentro de `web/` mantendo a letra do drive consistente (`D:\...`), para evitar falha de resolução de runner do Vitest v5 em caminhos com caixa mista.
- Nunca altere código de produção durante fases de auditoria ou planejamento sem aprovação explícita do mantenedor.
