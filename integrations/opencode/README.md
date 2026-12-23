# CoreMiner + OpenCode & Modelos Locais (Ollama / vLLM / LM Studio)

> **Status:**
> - **OpenCode (`1.19.6`):** **Conexão MCP `stdio` verificada localmente** — testado com o schema de `integrations/opencode/opencode.json` (`opencode mcp list --pure` → `✓ coreminer connected`, `COREMINER_DISABLE_USER_MODELS=1`). **Limite da evidência:** `mcp list` comprova apenas conexão/handshake MCP `stdio`, **não** comprova execução de ferramentas por um LLM nem isolamento *air-gap* completo do ambiente/cliente.
> - **Ollama (`0.40.16`) / vLLM / LM Studio:** **Compatível mediante configuração** (na estação auditada, o daemon Ollama encontra-se parado e sem modelos baixados; execução com LLM local ainda não demonstrada).

## Arquitetura Alvo para Execução Local / Offline
1. **Motor + MCP local (`stdio`):** `uv run --no-sync coreminer mcp` (sem escuta de rede, `COREMINER_DISABLE_USER_MODELS=1`).
2. **Servidor LLM local (não testado nesta estação):**
   - **Ollama:** usar `OLLAMA_NO_CLOUD=1` para evitar chamadas externas; o tamanho mínimo de contexto (`num_ctx`) e de parâmetros do modelo para *tool calling* confiável **ainda não foi demonstrado por benchmark neste repositório** (tratar referências como 30B / 64K apenas como heurística preliminar a validar).
   - **vLLM (servidor corporativo interno):** endpoint OpenAI-compatible `/v1` com saídas estruturadas.
3. **Cliente OpenCode:** copie `integrations/opencode/opencode.json` para a raiz do projeto ajustando o caminho absoluto do repositório e verifique a conexão MCP com:
   ```bash
   opencode mcp list --pure
   ```
   Aponte as skills em `skills/coreminer-*/SKILL.md`.
4. **Desinstalação:** remova a entrada `"coreminer"` do seu `opencode.json`.
