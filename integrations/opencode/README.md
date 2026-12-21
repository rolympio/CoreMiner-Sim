# CoreMiner + OpenCode & Modelos Locais 100% Air-Gapped (Ollama / vLLM / LM Studio)

> **Status:**
> - **OpenCode (`1.19.6`):** **Validado localmente em modo offline** — testado com o schema exato de `integrations/opencode/opencode.json` (`opencode mcp list --pure` → `✓ coreminer connected`, `COREMINER_DISABLE_USER_MODELS=1`).
> - **Ollama (`0.40.16`) / vLLM / LM Studio:** **Compatível mediante configuração — único modo 100% offline / zero egresso de dados** para dados industriais confidenciais de mineração (na estação auditada, o daemon Ollama encontra-se parado e sem modelos baixados).

## Arquitetura Air-Gapped
1. **Motor + MCP 100% local:** `uv run --no-sync coreminer mcp` (transporte `stdio`, sem rede, `COREMINER_DISABLE_USER_MODELS=1`).
2. **Servidor LLM local:**
   - **Ollama:** `OLLAMA_NO_CLOUD=1`, janela de contexto mínima `num_ctx 65536` (32K–64K tokens para evitar *tool schema bloat*).
   - **vLLM (servidor corporativo interno):** endpoint OpenAI-compatible `/v1` com *guided JSON / structured outputs*.
3. **Seleção mínima de modelo:** modelos com forte suporte a *tool calling* ≥ 30B parâmetros (modelos menores tendem a corromper JSON de circuitos complexos).
4. **Cliente OpenCode / Cline:** copie `integrations/opencode/opencode.json` para a raiz do projeto ajustando o caminho absoluto do repositório e verifique com:
   ```bash
   opencode mcp list --pure
   ```
   Aponte as skills em `skills/coreminer-*/SKILL.md`.
5. **Desinstalação:** remova a entrada `"coreminer"` do seu `opencode.json`.
