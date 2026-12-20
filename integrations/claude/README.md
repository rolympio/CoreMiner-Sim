# CoreMiner + Anthropic Claude (Desktop, Code e Enterprise)

> **Status:** **Compatível mediante configuração** (protocolo MCP `2025-03-26` testado via `tests/test_mcp_server.py`).

## Claude Desktop (`claude_desktop_config.json`)
Copie o conteúdo de `claude_desktop_config.json` (ajustando o caminho do repositório local):

```json
{
  "mcpServers": {
    "coreminer": {
      "command": "uv",
      "args": ["--directory", "/CAMINHO/PARA/CoreMiner-Sim", "run", "--no-sync", "coreminer", "mcp"],
      "env": {
        "COREMINER_DISABLE_USER_MODELS": "1"
      }
    }
  }
}
```

## Claude Code & Agent Skills
- Copie ou crie link simbólico de `skills/coreminer-*` para `.claude/skills/`.
- Em **Claude for Teams / Enterprise**, conecte o servidor remoto `Streamable HTTP` (`POST /mcp` com OAuth 2.1) após opt-in administrativo.
