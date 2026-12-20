# CoreMiner + OpenCode & Modelos Locais 100% Air-Gapped (Ollama / vLLM / LM Studio)

> **Status:** **Compatível mediante configuração — único modo 100% offline / zero egresso de dados** para dados industriais confidenciais de mineração.

## Arquitetura Air-Gapped
1. **Motor + MCP 100% local:** `uv run --no-sync coreminer mcp` (transporte `stdio`, sem rede, `COREMINER_DISABLE_USER_MODELS=1`).
2. **Servidor LLM local:**
   - **Ollama:** `OLLAMA_NO_CLOUD=1`, janela de contexto mínima `num_ctx 65536` (32K–64K tokens para evitar *tool schema bloat*).
   - **vLLM (servidor corporativo interno):** endpoint OpenAI-compatible `/v1` com *guided JSON / structured outputs*.
3. **Seleção mínima de modelo:** modelos com forte suporte a *tool calling* ≥ 30B parâmetros (modelos menores tendem a corromper JSON de circuitos complexos).
4. **Cliente OpenCode / Cline:** conectar o MCP `coreminer` via `opencode mcp add` (ou `opencode.json` abaixo) e apontar as skills em `skills/coreminer-*/SKILL.md`.
