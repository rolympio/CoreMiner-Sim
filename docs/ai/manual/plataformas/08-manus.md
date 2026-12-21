# 8. Manus

> **Status real na `v0.4.0`:** compatível mediante configuração (via integração MCP ou fluxo assistido com CLI `coreminer`). **Limite:** ainda não houve teste automatizado ponta a ponta dentro do ambiente Manus neste repositório.

---

## 8.1 Como baixar e instalar

1. **No seu ambiente local:** clone e sincronize o CoreMiner-Sim `v0.4.0`:
   ```powershell
   git clone https://github.com/rolympio/CoreMiner-Sim.git
   cd CoreMiner-Sim
   uv sync --locked
   ```
2. **Opção A — Uso com servidor MCP local (quando o cliente/ambiente Manus suportar MCP `stdio`):**
   Configure o comando padrão do servidor MCP oficial:
   - **Comando:** `uv`
   - **Argumentos:** `["--directory", "/CAMINHO/PARA/CoreMiner-Sim", "run", "--no-sync", "coreminer", "mcp"]`
   - **Variável de ambiente obrigatória:** `COREMINER_DISABLE_USER_MODELS=1`
3. **Opção B — Uso no sandbox/nuvem Manus (sem acesso ao seu disco local):**
   - Forneça ao Manus apenas **dados sintéticos ou públicos** (ex.: `examples/ai/`) e peça que ele execute a CLI oficial `uv run coreminer ...` no ambiente dele (clonando o repositório público `https://github.com/rolympio/CoreMiner-Sim`).

---

## 8.2 Como chamar e usar

- **Executar fluxo completo reproduzível:**
  > *"Clone `rolympio/CoreMiner-Sim`, rode `uv sync --locked` e execute `uv run python examples/ai/demo_01_messy_spreadsheet_e2e.py`. Traga os números exatos de P80, iterações, resíduo global e os avisos de segurança sem alterar o solver."*
- **Construir e simular circuito via MCP:**
  > *"Use `get_model_parameters`, `validate_flowsheet` e `run_simulation` no MCP `coreminer`. Apresente todas as unidades explícitas e o aviso científico de não validação industrial."*

---

## 8.3 Segurança, limites e desinstalação
- **Atenção a dados confidenciais:** o Manus opera em infraestrutura em nuvem. **Nunca** envie planilhas confidenciais de planta, dados proprietários ou credenciais para sessões em nuvem sem autorização formal de segurança da informação.
- Nunca exponha `uvicorn coreminer.api:app` da sua máquina para a internet sem OAuth 2.1 (Gate 3).
- **Desinstalação:** remova a configuração do servidor MCP `coreminer` no painel do Manus (ou exclua o clone temporário na sessão).
