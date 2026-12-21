# Integrações Multiplataforma — CoreMiner AI Integration

> **Honestidade Técnica Obrigatória:** Esta matriz separa explicitamente o que está **implementado e testado localmente no protocolo (Python API, CLI, REST OpenAPI e MCP `stdio`/`POST /mcp`)** do que permanece em **compatibilidade teórica ou pendente de validação em cliente/tenant corporativo real**. Nenhuma plataforma remota é declarada "validada em produção" sem execução real no ambiente alvo.

## Matriz Consolidada de Compatibilidade (Atualizada após Auditoria Independente)

| Prioridade | Plataforma | Transporte / Mecanismo | Classificação Honesta Atual | Validação Real Executada | Pacote |
|---|---|---|---|---|---|
| **Core** | **Python API (`import coreminer`)** | In-process Python | **Implementada e validada** | 100% testada (`tests/test_public_api.py`, 20 demos) | `src/coreminer/__init__.py` |
| **Core** | **CLI (`coreminer`)** | Shell / `--json` | **Implementada e validada** | 100% testada (`tests/test_cli.py`) | `src/coreminer/cli.py` |
| **Core** | **MCP Server (`stdio` + `POST /mcp`)** | JSON-RPC 2.0 `2025-03-26` | **Implementada e validada localmente** | 100% cobertura (`tests/test_mcp_server.py`) + subprocesso real (`verify_mcp_connection.py`) | `src/coreminer/mcp_server.py` |
| **P0** | **Microsoft 365 Copilot** | Declarative Agent + OpenAPI / MCP HTTP | **Pendente de validação corporativa (Gate 3)** | `operation_id`s sincronizados com `web/openapi.json`; **sem tenant M365 corporativo testado** | [microsoft/](./microsoft/README.md) |
| **P0** | **Microsoft Excel** | Task Pane Add-in Office.js (`manifest.xml` + proxy HTTPS mesma origem) + Excel Adapter Python | **Adapter Python e proxy HTTP/HTTPS TLS real validados; Nível 6 (Office.js no Excel Desktop) PENDENTE** | `17/17` testes unitários/segurança (incl. TLS real) + `6/6` testes contra `uvicorn` real; HTTP/HTTPS `200` não prova execução Office.js dentro do Excel Desktop | [excel/](./excel/README.md) |
| **P0** | **Microsoft Copilot Studio / Power Platform** | Custom Connector / Power Automate / Power BI | **Pendente de validação corporativa (Gate 3)** | Arquitetura e custos (*Copilot Credits*) documentados; **sem tenant Power Platform testado** | [copilot-studio/](./copilot-studio/README.md) |
| **P0** | **GitHub Copilot (VS Code)** | `.vscode/mcp.json` (`stdio`) + `.github/copilot-instructions.md` | **Compatível mediante configuração (protocolo `stdio` validado)** | Subprocesso `coreminer mcp` validado; aguarda captura interativa no VS Code | [github-copilot/](./github-copilot/README.md) |
| **P1** | **Claude Desktop & Claude Code** | MCP `stdio` + `skills/` | **Conexão MCP `stdio` verificada no Claude Code (`√ Connected`); execução de ferramenta por LLM não testada** | `claude` `2.1.332` (`claude mcp list` → `coreminer ... - √ Connected`, `COREMINER_DISABLE_USER_MODELS=1`) + `verify_mcp_connection.py` (`13` tools); não comprova invocação por LLM | [claude/](./claude/README.md) |
| **P1** | **ChatGPT & OpenAI Codex** | Codex CLI (`stdio`) / Apps remotos (`POST /mcp` + OAuth) | **Compatível mediante configuração (Codex `stdio`); remoto pendente de auth** | OpenAPI 3.1 + `POST /mcp` validados localmente; remoto bloqueado por OAuth 2.1 | [chatgpt/](./chatgpt/README.md) |
| **P1** | **Google Gemini & Antigravity** | MCP `stdio` + `skills/` | **Compatível mediante configuração (protocolo `stdio` validado)** | Subprocesso `stdio` e 16 `SKILL.md` validados; aguarda teste em cliente Gemini CLI externo | [gemini/](./gemini/README.md) |
| **P2** | **OpenCode / Ollama / LM Studio (Air-Gapped)** | MCP `stdio` local (`OLLAMA_NO_CLOUD=1`) | **Conexão MCP `stdio` verificada no OpenCode (`✓ connected`); execução por LLM e air-gap completo não demonstrados** | `opencode` `1.19.6` (`opencode mcp list --pure` com schema de `opencode.json` → `✓ coreminer connected`); Ollama `0.40.16` instalado com daemon parado e sem modelos baixados | [opencode/](./opencode/README.md) |

> **Nota sobre pré-requisitos para acesso remoto (M365, Excel Add-in, ChatGPT remoto, Claude Enterprise):** O servidor FastAPI local (`src/coreminer/api.py`) restringe por padrão `Host` e `Origin` a `127.0.0.1` / `localhost` / `[::1]` e **não** expõe serviço em rede pública antes da implementação de OAuth 2.1 / Entra ID e aprovação de segurança (Gate 3 / `SEC-R01`).

## Verificação Unificada de Comunicação + Execução Real do Solver

```bash
uv run --no-sync python integrations/verify_mcp_connection.py
```
