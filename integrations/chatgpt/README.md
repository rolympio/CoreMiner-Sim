# CoreMiner + OpenAI ChatGPT & Codex

> **Status:** **Compatível mediante configuração**.

## OpenAI Codex (Local)
- O Codex lê automaticamente `AGENTS.md` e skills no padrão `agentskills.io` (`skills/coreminer-*/SKILL.md`).
- Configure o servidor MCP `stdio` com `uv --directory <REPO> run --no-sync coreminer mcp`.

## ChatGPT (Connectors / Apps SDK)
- Conecte o servidor remoto `Streamable HTTP` (`https://<COREMINER_HTTPS_BASE_URL>/mcp`) com OAuth 2.1 / Entra ID (ou importe `web/openapi.json` em ambientes compatíveis com OpenAPI).
- **Segurança:** nunca enviar planilhas industriais confidenciais para contas pessoais sem contrato Zero-Data-Retention (ZDR).
