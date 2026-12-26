# Capítulo 4 — Integrações com Plataformas de IA e Excel

Este capítulo oferece um resumo rápido. Para o passo a passo completo (**como baixar, instalar, chamar, usar, verificar segurança e desinstalar**) de cada ferramenta, abra o capítulo dedicado em **[Guia por Plataforma de IA (`plataformas/`)](./plataformas/README.md)**:

1. [Microsoft 365 Copilot & Excel](./plataformas/01-microsoft-365-copilot.md)
2. [Claude Code & Claude Desktop](./plataformas/02-claude-code.md)
3. [OpenAI Codex](./plataformas/03-openai-codex.md)
4. [VS Code (GitHub Copilot), Cursor, Windsurf & Cline](./plataformas/04-vscode-cursor-windsurf.md)
5. [Google Antigravity & Google Gemini](./plataformas/05-google-antigravity.md)
6. [ChatGPT](./plataformas/06-chatgpt.md)
7. [DeepSeek](./plataformas/07-deepseek.md)
8. [Manus](./plataformas/08-manus.md)
9. [OpenCode, Ollama & LM Studio (Execução Local)](./plataformas/09-opencode-e-modelos-locais.md)
10. [Muse (Coordenação Editorial & AI Academy)](./plataformas/10-muse-editorial.md)

---

## 1. Claude Code (Conexão MCP `stdio` Verificada Localmente)

> **Evidência real verificada:** `claude` `2.1.332` — `claude mcp list` retornou `coreminer: uv --directory ... run --no-sync coreminer mcp - √ Connected`.  
> **Limite da evidência:** `mcp list` comprova o handshake/conexão MCP `stdio`; ainda não houve benchmark de execução autônoma disparada por LLM.

### Instalação (bash / zsh / Git Bash)

```bash
claude mcp add --scope local --transport stdio coreminer \
  -e COREMINER_DISABLE_USER_MODELS=1 -- \
  uv --directory /CAMINHO/PARA/CoreMiner-Sim run --no-sync coreminer mcp
```

*(No Windows PowerShell 5.1, evite `--` sem escape passando via JSON ou usando Git Bash; ver [integrations/claude/README.md](../../../integrations/claude/README.md).)*

### Verificação e Desinstalação

```bash
claude mcp get coreminer
claude mcp list
# Para remover:
claude mcp remove coreminer -s local
```

Para disponibilizar as 16 Agent Skills no Claude Code, copie ou crie link simbólico de `skills/coreminer-*` para `.claude/skills/`.

---

## 2. OpenCode & Modelos Locais (Conexão MCP `stdio` Verificada Localmente)

> **Evidência real verificada:** `opencode` `1.19.6` — `opencode mcp list --pure` usando o schema de [integrations/opencode/opencode.json](../../../integrations/opencode/opencode.json) retornou `✓ coreminer connected`.  
> **Limite da evidência:** comprova conexão MCP `stdio`; execução com LLM local (Ollama/vLLM) e isolamento *air-gap* completo do host ainda não foram benchmarkados neste repositório.

1. Copie `integrations/opencode/opencode.json` para a raiz do projeto.
2. Ajuste `"/CAMINHO/PARA/CoreMiner-Sim"` para o diretório absoluto do repositório e mantenha `"COREMINER_DISABLE_USER_MODELS": "1"`.
3. Verifique com `opencode mcp list --pure`.
4. Ao usar **Ollama**, configure `OLLAMA_NO_CLOUD=1` para impedir envio de dados à nuvem *(qualquer recomendação de porte de modelo ou janela de contexto deve ser tratada como heurística preliminar até benchmark dedicado)*.

---

## 3. GitHub Copilot (VS Code)

1. Copie [integrations/github-copilot/mcp.json](../../../integrations/github-copilot/mcp.json) para `.vscode/mcp.json`.
2. O comando utiliza `${workspaceFolder}` com `uv run --no-sync coreminer mcp` e `COREMINER_DISABLE_USER_MODELS=1`.
3. O arquivo `.github/copilot-instructions.md` reforça as regras científicas e de segurança no editor.

---

## 4. Microsoft Excel — Suplemento Office.js (`integrations/excel/` — Prévia Local)

> **Status honesto (Matriz de 9 Níveis):**
> - **Níveis 1 a 5 (Documentado, Implementado, Compilado, Mocks, Backend real HTTP e HTTPS TLS real):** **ATENDIDOS** (`17/17` testes unitários/segurança + `6/6` testes contra `uvicorn` real).
> - **Nível 6 (Execução Office.js comprovada dentro do Excel Desktop):** **`PENDENTE`** (ver [VALIDATION_MATRIX.md](../../integrations/microsoft/VALIDATION_MATRIX.md)).

### Como subir a prévia local (custo `\$0`)

1. **Terminal 1 — Backend oficial CoreMiner-Sim:**
   ```powershell
   $env:COREMINER_DISABLE_USER_MODELS = "1"
   uv run --no-sync uvicorn coreminer.api:app --host 127.0.0.1 --port 8000
   ```
2. **Terminal 2 — Compilar e iniciar servidor HTTPS + proxy mesma origem:**
   ```powershell
   cd integrations/excel
   npm install
   npm run build
   # Gere .certs/localhost.pem e .certs/localhost-key.pem (gitignored) conforme integrations/excel/README.md
   npm run dev
   ```
3. O proxy local (`scripts/dev-server.mjs`) escuta apenas em `127.0.0.1:3443`, exige `Host` local e `Origin` exato de mesma origem, bloqueia downgrade `http://` em HTTPS e libera exclusivamente 5 rotas (`GET /api/health`, `GET /api/projects/example`, `POST /mcp`, `POST /api/simulate`, `POST /api/export/xlsx`).
4. **Regra científica inegociável:** o suplemento contém **zero equações científicas em JavaScript/TypeScript** — todas as 5 funções (`CoreMiner.InspectDataset`, `P80`, `MassBalance`, `Hydrocyclone`, `Simulate`) delegam 100% ao solver oficial.

Guia completo de instalação e remoção do catálogo compartilhado no Windows: [integrations/excel/README.md](../../../integrations/excel/README.md).

---

## 5. Microsoft 365 Copilot, Teams, SharePoint e Power Platform (Gate 3 — Bloqueado)

Os manifestos (`integrations/microsoft/manifest.json`, `declarativeAgent.json`, `ai-plugin.json`) e templates de aprovação humana (`integrations/copilot-studio/`) já passam por validação estrutural de schema e paridade 1:1 com `web/openapi.json`, **mas ainda não estão homologados para uso corporativo**:
- Contas pessoais Microsoft (MSA) **não** suportam Agentes Declarativos nem API Plugins.
- Implantação corporativa exige **tenant Microsoft Entra ID**, licenciamento M365 Copilot / Copilot Studio, endpoint HTTPS corporativo e validação criptográfica de JWT OAuth 2.1 no backend (`SEC-R01` / Gate 3).
- Detalhes completos em [LICENSING_AND_COSTS.md](../../integrations/microsoft/LICENSING_AND_COSTS.md) e [SECURITY_AND_CORPORATE_PLAN.md](../../integrations/microsoft/SECURITY_AND_CORPORATE_PLAN.md).
