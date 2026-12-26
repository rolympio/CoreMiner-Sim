# 3. OpenAI Codex

> **Status real na `v0.4.0`:** compatível mediante configuração via MCP `stdio` (`2025-03-26`, 15 tools) + descoberta nativa de `AGENTS.md` e `skills/coreminer-*/SKILL.md`.

---

## 3.1 Como baixar e instalar

1. Sincronize o repositório local:
   ```powershell
   git clone https://github.com/rolympio/CoreMiner-Sim.git
   cd CoreMiner-Sim
   uv sync --locked
   ```
2. Instale o **OpenAI Codex CLI** (`npm install -g @openai/codex`) ou abra o aplicativo Codex Desktop autenticado na sua conta OpenAI.
3. Registre o servidor MCP `coreminer` em `~/.codex/config.toml` (ou via `codex mcp add`):
   ```toml
   [mcp_servers.coreminer]
   command = "uv"
   args = ["--directory", "D:/Repos/CoreMiner-Sim", "run", "--no-sync", "coreminer", "mcp"]

   [mcp_servers.coreminer.env]
   COREMINER_DISABLE_USER_MODELS = "1"
   ```
4. O Codex lê automaticamente o arquivo `AGENTS.md` na raiz do repositório e as 16 skills em `skills/coreminer-*/SKILL.md` (padrão `agentskills.io`).

---

## 3.2 Como chamar e usar

Abra o Codex dentro da pasta do repositório (`codex`) e envie prompts diretos:

- *"Inspecione `examples/ai/` e execute `demo_01_messy_spreadsheet_e2e.py` usando a ferramenta oficial do CoreMiner, resumindo os números de P80 e resíduo."*
- *"Use `get_model_parameters` para `grinding.plitt_cyclone`, monte um projeto válido e rode `run_simulation` sem alterar o solver oficial."*
- *"Use `run_sensitivity_analysis` variando a pressão de alimentação do ciclone e gere o relatório com `generate_report`."*

---

## 3.3 Como verificar funcionamento
- Rode `uv run --no-sync python integrations/verify_mcp_connection.py` para confirmar `all_passed: true` e paridade `0,0 µm`.
- No Codex, verifique se a chamada às ferramentas `coreminer.*` aparece explicitamente no log de execução de ferramentas (nunca aceite números calculados apenas no texto do LLM).

---

## 3.4 Segurança, limites e desinstalação
- **Segurança:** mantenha `COREMINER_DISABLE_USER_MODELS=1` e não envie planilhas confidenciais de planta sem autorização corporativa / política ZDR.
- **Desinstalação:** remova o bloco `[mcp_servers.coreminer]` de `~/.codex/config.toml`.
