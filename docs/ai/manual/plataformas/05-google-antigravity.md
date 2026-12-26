# 5. Google Antigravity & Google Gemini

> **Status real na `v0.4.0`:** fluxo nativo de skills (`.agents/skills/` + `skills/`), regras (`GEMINI.md`, `AGENTS.md`) e execução CLI/MCP local validados no **Google Antigravity**; clientes externos **Gemini CLI / Vertex AI** compatíveis mediante configuração.

---

## 5.1 Como baixar e instalar

1. Clone e sincronize o repositório CoreMiner-Sim:
   ```powershell
   git clone https://github.com/rolympio/CoreMiner-Sim.git
   cd CoreMiner-Sim
   uv sync --locked
   ```
2. **No Google Antigravity:**
   - Abra a pasta do repositório como workspace ativo.
   - O Antigravity carrega automaticamente `GEMINI.md`, `AGENTS.md`, as regras em `.agents/rules/`, as skills internas em `.agents/skills/` e o catálogo de 16 skills de usuário em `skills/`.
   - Para conectar também o servidor MCP `stdio`, registre o comando:
     ```json
     {
       "mcpServers": {
         "coreminer": {
           "command": "uv",
           "args": ["--directory", "D:/Repos/CoreMiner-Sim", "run", "--no-sync", "coreminer", "mcp"],
           "env": {
             "COREMINER_DISABLE_USER_MODELS": "1"
           }
         }
       }
     }
     ```
3. **No Gemini CLI (`@google/gemini-cli`):** adicione o mesmo bloco `mcpServers.coreminer` em `~/.gemini/settings.json`.

---

## 5.2 Como chamar e usar

- **Via linguagem natural com skills carregadas automaticamente:**
  > *"Use a skill `coreminer-data-import` para inspecionar `dados_ensaio.xlsx`, validar monotonicidade e executar o solver oficial sem inventar parâmetros faltantes."*
- **Via CLI oficial diretamente no terminal do Antigravity:**
  > *"Rode `uv run --no-sync coreminer simulate circuito.json --json` e gere o relatório técnico em Markdown com `coreminer report`."*
- **Síntese de circuitos (`v0.4.0`):**
  > *"Execute `coreminer synthesize` ou a tool MCP `synthesize_circuit` respeitando os tetos de 120 s e 40 candidatos."*

---

## 5.3 Segurança, limites e desinstalação
- Mantenha `COREMINER_DISABLE_USER_MODELS=1` e o sandbox de terminal ativo sempre que possível.
- Para uso corporativo com **Vertex AI / Google Workspace**, exponha `POST /mcp` somente atrás de autenticação OAuth 2.0 / IAM (Gate 3).
- **Desinstalação:** remova a entrada `coreminer` da configuração MCP do Antigravity / `~/.gemini/settings.json`.
