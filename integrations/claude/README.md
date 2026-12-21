# CoreMiner + Anthropic Claude (Desktop, Code e Enterprise)

> **Status:**
> - **Claude Code (`2.1.332`):** **Validado localmente** — servidor MCP `coreminer` (`stdio`, `COREMINER_DISABLE_USER_MODELS=1`) registrado e verificado em tempo real (`claude mcp list` → `coreminer: uv --directory ... run --no-sync coreminer mcp - √ Connected`).
> - **Claude Desktop:** **Compatível mediante configuração** (mesmo servidor `stdio` `2025-03-26`, 13 tools).
> - **Claude for Teams / Enterprise (remoto):** **Pendente de OAuth 2.1 (Gate 3)**.

## Claude Code (Instalação Validada)

Em bash/zsh ou via Node/JSON no Windows (evite `--` sem escape em PowerShell 5.1):

```bash
claude mcp add --scope local --transport stdio coreminer \
  -e COREMINER_DISABLE_USER_MODELS=1 -- \
  uv --directory /CAMINHO/PARA/CoreMiner-Sim run --no-sync coreminer mcp
```

Verificação de conectividade (sem consumir créditos de LLM):

```bash
claude mcp get coreminer
claude mcp list
```

Desinstalação:

```bash
claude mcp remove coreminer -s local
```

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

## Agent Skills & Enterprise
- Copie ou crie link simbólico de `skills/coreminer-*` para `.claude/skills/`.
- Em **Claude for Teams / Enterprise**, conecte o servidor remoto `Streamable HTTP` (`POST /mcp` com OAuth 2.1) apenas após implementação de autenticação e aprovação de segurança (Gate 3).
