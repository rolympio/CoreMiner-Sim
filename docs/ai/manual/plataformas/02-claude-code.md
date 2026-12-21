# 2. Claude Code & Claude Desktop (Anthropic)

> **Status real na `v0.4.0`:**
> - **Claude Code (`2.1.332`):** **conexão MCP `stdio` verificada localmente** (`claude mcp list` → `coreminer ... - √ Connected`). **Limite:** comprova handshake/saúde MCP `stdio`, ainda sem benchmark de execução autônoma por LLM.
> - **Claude Desktop:** compatível mediante configuração (mesmo servidor `stdio`, 15 tools).
> - **Claude for Teams / Enterprise remoto:** pendente de OAuth 2.1 (Gate 3).

---

## 2.1 Como baixar e instalar

### Pré-requisito: CoreMiner-Sim sincronizado
```powershell
git clone https://github.com/rolympio/CoreMiner-Sim.git
cd CoreMiner-Sim
uv sync --locked
```

### Opção A — Claude Code (CLI)
1. Instale o Claude Code (`npm install -g @anthropic-ai/claude-code`) e autentique sua conta Anthropic.
2. **No Linux / macOS / Git Bash:**
   ```bash
   claude mcp add --scope local --transport stdio coreminer \
     -e COREMINER_DISABLE_USER_MODELS=1 -- \
     uv --directory /CAMINHO/PARA/CoreMiner-Sim run --no-sync coreminer mcp
   ```
3. **No Windows PowerShell 5.1** *(evita perda do `--` pelo PowerShell)*: use `claude mcp add-json` via Node ou Git Bash:
   ```powershell
   node -e "const {spawnSync}=require('node:child_process'); const cfg=JSON.stringify({type:'stdio',command:'uv',args:['--directory','D:/Repos/CoreMiner-Sim','run','--no-sync','coreminer','mcp'],env:{COREMINER_DISABLE_USER_MODELS:'1'}}); spawnSync(process.env.APPDATA+'\\npm\\node_modules\\@anthropic-ai\\claude-code\\bin\\claude.exe',['mcp','add-json','--scope','local','coreminer',cfg],{stdio:'inherit'});"
   ```
4. *(Opcional — 16 Agent Skills)* Copie ou crie link simbólico de `skills/coreminer-*` para `.claude/skills/`.

### Opção B — Claude Desktop
1. Abra o arquivo `%APPDATA%\Claude\claude_desktop_config.json` (Windows) ou `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS).
2. Copie o conteúdo de [integrations/claude/claude_desktop_config.json](../../../../integrations/claude/claude_desktop_config.json), substituindo `/CAMINHO/PARA/CoreMiner-Sim` pelo caminho absoluto do repositório.
3. Reinicie o Claude Desktop.

---

## 2.2 Como chamar e usar

No terminal do projeto, execute `claude` e utilize linguagem natural em português:

- **Explorar equipamentos disponíveis:**
  > *"Use a ferramenta `list_equipment_models` do CoreMiner e liste os modelos de hidrociclone e moagem disponíveis."*
- **Inspecionar e importar planilha desorganizada:**
  > *"Use `inspect_dataset` no arquivo `dados_lab.xlsx`. Mostre as abas, avisos de segurança e me peça confirmação das colunas e unidades antes de importar."*
- **Simular circuito fechado:**
  > *"Carregue o projeto demonstrativo oficial e execute `run_simulation` no CoreMiner. Apresente iterações, resíduo global de massa e P80 do overflow."*
- **Sintetizar topologias de concentração (`v0.4.0`):**
  > *"Consulte `list_topology_rules` e use `synthesize_circuit` para avaliar alternativas de concentração mantendo as restrições do pedido."*

---

## 2.3 Como verificar que conectou ao solver oficial

Execute sem consumir créditos de LLM:
```bash
claude mcp get coreminer
claude mcp list
```
Resultado esperado: `coreminer: uv --directory ... run --no-sync coreminer mcp - √ Connected`.

---

## 2.4 Segurança, limites e desinstalação
- Mantenha sempre `"COREMINER_DISABLE_USER_MODELS": "1"`.
- **Dados industriais confidenciais:** lembre que prompts e trechos enviados ao Claude trafegam para a nuvem da Anthropic (use apenas dados sintéticos/públicos ou contrato corporativo com *Zero Data Retention*).
- **Desinstalação:** `claude mcp remove coreminer -s local` (ou remova a entrada `"coreminer"` do `claude_desktop_config.json`).
