# CoreMiner + Google Gemini & Antigravity

> **Status:** **Implementada e validada** no ambiente local Antigravity.

## Configuração
- **Antigravity / Gemini CLI:** descobre automaticamente `GEMINI.md`, `AGENTS.md` e skills em `.agents/skills/` (desenvolvimento) e `skills/` (usuário final).
- **MCP local (`stdio`):** registre `uv --directory <REPO> run --no-sync coreminer mcp` com `COREMINER_DISABLE_USER_MODELS=1`.
- **Vertex AI Agent Builder / ADK:** conecte `web/openapi.json` ou o endpoint remoto `POST /mcp` (`Streamable HTTP`) protegido por IAM/OAuth 2.0.
