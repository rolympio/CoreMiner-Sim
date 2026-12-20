# CoreMiner Agent for Microsoft 365 Copilot (`integrations/microsoft/`)

Pacote de **Agente Declarativo (v1.4)** + **API Plugin OpenAPI (v2.4)** + template **Remote MCP Server (v2.4)** + **Microsoft 365 App Manifest (v1.19)** para integração corporativa do CoreMiner-Sim ao Microsoft 365 Copilot.

> **Classificação honesta (Matriz de 9 Níveis):**
> - **Níveis 1 a 4 (Documentada, Implementada, Validada contra schemas Microsoft, Paridade OpenAPI verificada):** **ATENDIDOS**.
> - **Níveis 6 a 9 (Execução no Microsoft 365 Copilot real, OAuth Entra ID real, E2E e Produção):** **BLOQUEADOS POR LICENCIAMENTO/CONTA** no ambiente atual (conta pessoal Microsoft — MSA — não suporta agentes declarativos nem API plugins corporativos; requer tenant Microsoft Entra ID + licença M365 Copilot ou Copilot Studio PAYG).

---

## 1. Arquivos do Pacote

| Arquivo | Função | Estado |
|---|---|---|
| `manifest.json` | Microsoft 365 App Manifest v1.19 (`copilotAgents.declarativeAgents`) | Validado estruturalmente; contém placeholder `<COREMINER_HTTPS_HOST>` |
| `declarativeAgent.json` | Definição do Agente Declarativo v1.4 (instruções científicas e de segurança pt-BR) | Validado contra schema oficial Microsoft v1.4 |
| `ai-plugin.json` | API Plugin v2.4 (OpenAPI) mapeando as 5 operações oficiais (`listEquipment`, `simulateProject`, `calibratePlitt`, `designGrinding`, `mcpCall`) | Validado contra schema v2.4 e 1:1 com `web/openapi.json` |
| `ai-plugin.mcp-remote.example.json` | Template de referência para `RemoteMCPServer` (`/mcp` Streamable HTTP + `OAuthPluginVault`) | Template corporativo (depende de OAuth 2.1 + SSE/HTTPS no backend) |
| `color.png` / `outline.png` | Ícones oficiais (`192×192` e `32×32`) gerados por `scripts/package-m365-app.mjs` | Gerados e verificados |
| `scripts/package-m365-app.mjs` | Validador de paridade OpenAPI + gerador de ícones | Executado e aprovado |

---

## 2. Realidade de Conta Pessoal vs. Tenant Corporativo (Microsoft Learn 2026)

1. **Conta Pessoal Microsoft (MSA / Microsoft 365 Personal/Family):** **não suporta** criação, sideload ou distribuição de Agentes Declarativos com API Plugins no Microsoft 365 Copilot. Além disso, o Copilot consumidor possui limites diários de uso (observado na sessão do Edge).
2. **Conta Corporativa / Escolar (Microsoft Entra ID):** requisito obrigatório para:
   - Microsoft 365 Agents Toolkit (VS Code) e Developer Portal;
   - Upload de aplicativos personalizados (*Custom App Uploading* habilitado no tenant);
   - Cofre `OAuthPluginVault` (OAuth 2.0 + PKCE sem segredos no código);
   - Execução por usuários com licença **Microsoft 365 Copilot (`\$30/usuário/mês`)** ou **Copilot Studio Pay-As-You-Go**.
3. **Alternativa funcional imediata a custo `\$0`:** utilizar o **Excel Office.js Add-in (`integrations/excel/manifest.xml`)** via sideload em Pasta Compartilhada Confiável no Excel Desktop `ProPlus2024Volume` conectado ao backend local.

---

## 3. Validação Local do Pacote (Sem Custos e Sem Expor Localhost)

```powershell
node integrations/microsoft/scripts/package-m365-app.mjs
```

---

## 4. Implantação em Tenant Corporativo Autorizado (Somente Após Gate 3 + Aprovação)

1. Subir o backend CoreMiner-Sim em ambiente HTTPS corporativo privado (ex.: Azure Container Apps) com `COREMINER_DISABLE_USER_MODELS=1`, validação JWT Entra ID e `COREMINER_ALLOWED_HOSTS` / `COREMINER_ALLOWED_ORIGINS` restritos (ver `docs/integrations/microsoft/BACKEND_DEPENDENCIES.md`).
2. Registrar a aplicação no **Microsoft Entra ID** e criar a entrada de credencial no **Teams Developer Portal / Agents Toolkit** para obter o `reference_id` do `OAuthPluginVault`.
3. Substituir os placeholders `<COREMINER_HTTPS_HOST>`, `<COREMINER_HTTPS_BASE_URL>` e `<ENTRA_OAUTH_VAULT_ID>` em `manifest.json` e `ai-plugin.json` via variáveis de ambiente do **Microsoft 365 Agents Toolkit** (nunca commitar segredos!).
4. Compactar `manifest.json`, `declarativeAgent.json`, `ai-plugin.json`, `color.png` e `outline.png` em `.zip` e publicar em **M365 Admin Center → Integrated Apps** para grupo piloto autorizado.

---

## 5. Desinstalação / Remoção Corporativa

1. Em **M365 Admin Center → Integrated Apps**, localizar `CoreMiner-Sim` e clicar em **Remove app**.
2. Revogar a entrada `OAuthPluginVault` e o App Registration no **Microsoft Entra ID**.
