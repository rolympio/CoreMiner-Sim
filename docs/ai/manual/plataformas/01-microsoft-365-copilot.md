# 1. Microsoft 365 Copilot & Microsoft Excel

> **Status real na `v0.4.0`:**
> - **Excel Adapter Python + CLI/API:** implementado e testado.
> - **Excel Office.js Add-in (`integrations/excel/`):** compilado e validado em HTTP e HTTPS TLS real contra `uvicorn` (`17/17` + `6/6`); **Nível 6 (execução Office.js dentro do Excel Desktop) permanece `PENDENTE`**.
> - **Microsoft 365 Copilot (Teams / SharePoint / Copilot Studio):** manifestos validados estruturalmente contra `web/openapi.json`, mas **bloqueado para uso real** sem tenant corporativo Entra ID e OAuth 2.1 (Gate 3).

---

## 1.1 Como baixar e instalar

### A. Pré-requisito comum: CoreMiner-Sim `v0.4.0`
1. **Para usar o aplicativo desktop/web rapidamente no Windows:** baixe `CoreMinerSim-Setup-0.4.0.exe` em [GitHub Releases (`v0.4.0`)](https://github.com/rolympio/CoreMiner-Sim/releases/tag/v0.4.0).
2. **Para rodar o suplemento Excel local e os manifestos M365:** clone o repositório e sincronize o ambiente Python `uv` e Node 20+:
   ```powershell
   git clone https://github.com/rolympio/CoreMiner-Sim.git
   cd CoreMiner-Sim
   uv sync --locked
   cd integrations/excel
   npm install
   npm run build
   ```

### B. Configurar a prévia local do Suplemento Excel Desktop (`ProPlus2024Volume` ou M365)
1. **Inicie o backend oficial em loopback (Terminal 1):**
   ```powershell
   $env:COREMINER_DISABLE_USER_MODELS = "1"
   uv run --no-sync uvicorn coreminer.api:app --host 127.0.0.1 --port 8000
   ```
2. **Gere o certificado HTTPS local de desenvolvimento** (salvo em `integrations/excel/.certs/localhost.pem` e `localhost-key.pem`, ignorados pelo Git) e **inicie o servidor HTTPS + proxy mesma origem (Terminal 2):**
   ```powershell
   cd integrations/excel
   npm run dev
   ```
3. **Registre o Catálogo de Suplementos Confiáveis no Excel Desktop:** siga o passo a passo completo em [integrations/excel/README.md](../../../../integrations/excel/README.md) (pasta compartilhada somente-leitura contendo **apenas** `manifest.xml` + confiança local no certificado).

### C. Pacote Microsoft 365 Copilot (somente ambiente corporativo autorizado — Gate 3)
Os arquivos prontos para customização ficam em `integrations/microsoft/`:
- `manifest.json` (v1.19), `declarativeAgent.json` (v1.4), `ai-plugin.json` (v2.4 — 5 operações sincronizadas 1:1 com `web/openapi.json`).
- **Importante:** contas pessoais Microsoft (`@outlook.com`, `@hotmail.com`, `@gmail.com`) **não** permitem carregar Agentes Declarativos nem API Plugins. É obrigatório tenant Entra ID + licença corporativa M365 Copilot ou Copilot Studio.

---

## 1.2 Como chamar e usar

### No Suplemento Excel (prévia local)
1. No Excel Desktop: **Inserir → Meus Suplementos → PASTA COMPARTILHADA → CoreMiner-Sim → Adicionar**.
2. Na aba **Página Inicial**, clique em **Abrir CoreMiner**.
3. Clique em **Testar conectividade** (confirma `GET /api/health` + MCP `initialize` + `tools/list`).
4. Selecione uma tabela granulométrica na planilha e clique em **Inspecionar seleção** → revise os alertas → confirme colunas/unidades → execute **Importar / Simular** → clique em **Exportar para nova aba** (cria `CoreMiner_HHMMSS` preservando a aba original).

### Exemplos de prompts planejados para o Microsoft 365 Copilot (após Gate 3)
- *"Inspecione a planilha granulométrica selecionada, identifique unidades misturadas e avise se houver dados ausentes ou inconsistentes."*
- *"Simule o circuito demonstrativo oficial do CoreMiner e compare o P80 do overflow e o resíduo de balanço."*
- *"Sintetize alternativas de concentração mineral dentro das regras do CoreMiner sem inventar parâmetros."*

---

## 1.3 Como verificar que os cálculos vieram do solver oficial
- O suplemento contém **zero equações científicas em JavaScript/TypeScript**.
- No teste do circuito exemplo oficial, os resultados devem coincidir exatamente com `12` iterações, `5` correntes, `P80 = 106,67155647799014 µm` e resíduo `< 1e-8 t/h`.

---

## 1.4 Segurança, limites e desinstalação
- **Proxy local (`dev-server.mjs`):** escuta exclusivamente em `127.0.0.1`, exige `Host` e `Origin` exatos de mesma origem, bloqueia downgrade `http://` → `403`, bloqueia rotas administrativas (`/api/user-models/reload` → `403`) e aplica teto de `5 MB`.
- **Proteção contra Formula Injection:** células exportadas que iniciem com `=`, `+`, `-` ou `@` são sanitizadas.
- **Desinstalação:** remova o catálogo em *Excel → Opções → Central de Confiabilidade → Catálogos de Suplementos Confiáveis*, remova o compartilhamento SMB local e exclua `integrations/excel/.certs/`.
