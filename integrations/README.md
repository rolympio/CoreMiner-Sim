# Integrações Multiplataforma do CoreMiner-Sim (`integrations/`)

Todas as integrações seguem a arquitetura **Core-First / Single Source of Truth**: consomem exclusivamente a **API REST OpenAPI 3.1** ou o **MCP Server oficial (`coreminer mcp` / `POST /mcp`)**, sem duplicar o solver.

## Matriz de Status Verificado (2026-12-20)

| Prioridade | Plataforma | Pacote | Mecanismo | Classificação Real |
|---|---|---|---|---|
| **P0** | **Microsoft 365 Copilot** | [microsoft/](./microsoft/README.md) | Declarative Agent + API Plugin OpenAPI / MCP `Streamable HTTP` | **Dependente de licença / autorização** (manifestos prontos; validação em tenant M365 corporativo pendente) |
| **P0** | **Microsoft Excel** | [excel/](./excel/README.md) | Excel Task Pane Add-in (`Office.js` + Entra NAA) + API REST | **Implementada parcialmente** (manifesto e adaptador prontos; validação em tenant/Excel corporativo pendente) |
| **P0** | **Copilot Studio & Power Platform** | [copilot-studio/](./copilot-studio/README.md) | Custom Connector OpenAPI / MCP + Power Automate + Power BI | **Dependente de licença / autorização** (exige Power Platform Premium / DLP) |
| **P0** | **GitHub Copilot** | [github-copilot/](./github-copilot/README.md) | `.vscode/mcp.json` (`stdio`) + `.github/copilot-instructions.md` + `skills/` | **Compatível mediante configuração** (MCP `stdio` validado localmente) |
| **P1** | **Anthropic Claude** | [claude/](./claude/README.md) | MCP `stdio` (Desktop/Code) + `Streamable HTTP` (Enterprise) + `skills/` | **Compatível mediante configuração** (protocolo MCP 2025-03-26 testado) |
| **P1** | **OpenAI ChatGPT & Codex** | [chatgpt/](./chatgpt/README.md) | MCP `Streamable HTTP` (ChatGPT) / `stdio` (Codex) + `AGENTS.md` | **Compatível mediante configuração** |
| **P1** | **Google Gemini & Antigravity** | [gemini/](./gemini/README.md) | MCP `stdio`/`HTTP` + `GEMINI.md` + `skills/` | **Implementada e validada** (ambiente local verificado) |
| **P2** | **OpenCode & Modelos Locais (Air-Gapped)** | [opencode/](./opencode/README.md) | MCP `stdio` + Ollama/vLLM/LM Studio (zero egresso de dados) | **Compatível mediante configuração** (100% offline; requer modelo ≥30B, ctx 32–64K) |
