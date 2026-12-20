# CoreMiner + Microsoft Copilot Studio, Power Automate & Power BI

> **Status de validação:** **Dependente de licença / autorização** (exige Power Platform Premium para Custom Connectors / On-Premises Data Gateway e Copilot Credits PAYG para usuários sem licença M365 Copilot).

## Arquitetura Corporativa
1. **Custom Connector (OpenAPI 3.1):** importar `web/openapi.json` em Power Apps / Copilot Studio apontando para o backend corporativo CoreMiner (`COREMINER_DISABLE_USER_MODELS=1`) autenticado por Entra ID OAuth 2.0.
2. **MCP Tool no Copilot Studio:** conectar o endpoint remoto `https://<COREMINER_HTTPS_BASE_URL>/mcp` (`Streamable HTTP`) via wizard MCP do Copilot Studio com governança **Power Platform DLP** (classificar em *Business* com padrão de URL restrito).
3. **Fluxo Power Automate (Referência):**
   - Gatilho: novo relatório de laboratório salvo em biblioteca autorizada do SharePoint (`When a file is created`);
   - Passo 1: chamar `POST /mcp` (`inspect_dataset` + `import_dataset`);
   - Passo 2: enviar **Adaptive Card no Teams** para revisão e aprovação humana (*Human-in-the-Loop*);
   - Passo 3: após aprovação, chamar `POST /api/simulate` + `POST /api/export/xlsx`;
   - Passo 4: gravar o `.xlsx` gerado na pasta de resultados do SharePoint preservando o arquivo original intacto.
4. **Power BI:** consumir os arquivos `.xlsx` (5 abas padronizadas) ou JSON de saída da CLI/API (`coreminer simulate --json`, `coreminer sensitivity --json`) para dashboards comparativos de cenários, P80, recuperação e energia específica.
