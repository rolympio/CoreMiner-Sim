# 4. VS Code (GitHub Copilot), Cursor, Windsurf & Cline

> **Status real na `v0.4.0`:** compatível mediante configuração via MCP `stdio` (`2025-03-26`, 15 tools) + `.github/copilot-instructions.md` + `skills/`.

---

## 4.1 Como baixar e instalar

1. Clone e sincronize o CoreMiner-Sim:
   ```powershell
   git clone https://github.com/rolympio/CoreMiner-Sim.git
   cd CoreMiner-Sim
   uv sync --locked
   ```

### A. VS Code + GitHub Copilot (Agent Mode)
1. Copie [integrations/github-copilot/mcp.json](../../../../integrations/github-copilot/mcp.json) para `.vscode/mcp.json` na raiz do projeto:
   ```json
   {
     "servers": {
       "coreminer": {
         "type": "stdio",
         "command": "uv",
         "args": ["--directory", "${workspaceFolder}", "run", "--no-sync", "coreminer", "mcp"],
         "env": {
           "COREMINER_DISABLE_USER_MODELS": "1"
         }
       }
     }
   }
   ```
2. Abra a pasta no VS Code, clique em **Start** acima do servidor `coreminer` em `.vscode/mcp.json` e abra o **Copilot Chat** em **Agent Mode**.

### B. Cursor, Windsurf & Cline / Roo Code
1. Crie `.cursor/mcp.json` (Cursor) ou adicione no arquivo de configuração MCP do Windsurf / Cline:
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
2. Recarregue a janela do editor e confira as 15 ferramentas `coreminer` listadas na aba de MCP.

---

## 4.2 Como chamar e usar

No chat em modo Agente do editor:
- *"Liste as ferramentas MCP do CoreMiner e rode `run_benchmark` para confirmar a paridade do solver."*
- *"Inspecione `planilha_teste.xlsx` com `inspect_dataset`, valide a curva granulométrica com `validate_dataset` e me peça confirmação antes de simular."*
- *"Execute `synthesize_circuit` para comparar topologias de concentração dentro das regras de `list_topology_rules`."*

---

## 4.3 Segurança, limites e desinstalação
- `.github/copilot-instructions.md` reforça automaticamente as regras de integridade científica no VS Code.
- Nunca habilite carregamento de `user_models` ao usar agentes no editor (`COREMINER_DISABLE_USER_MODELS=1`).
- **Desinstalação:** remova `.vscode/mcp.json` (ou a entrada `coreminer` no seu editor).
