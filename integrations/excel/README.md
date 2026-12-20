# CoreMiner Excel Task Pane Add-in (`integrations/excel/`)

> **Status de validação:** **Implementada parcialmente** (arquitetura e cliente `Office.js` base prontos; validação em Excel Desktop/Web corporativo com Entra ID NAA pendente de tenant).

## Decisão Arquitetural
- *Python in Excel (`=PY()`)* bloqueia chamadas de rede externas; *Office Scripts* falha com `fetch()` via Power Automate; *Copilot skills for Excel* está em **Preview** (não recomendado para produção).
- O caminho GA mais estável e sem exigência de licença Microsoft 365 Copilot (\$30/mês) é um **Excel Task Pane Add-in (`Office.js` + Entra ID Nested App Authentication / MSAL.js)** que lê intervalos selecionados e invoca a **API REST / `/mcp` oficial do CoreMiner-Sim** (zero duplicação de equações!).

## Funções Planejadas sobre a API Oficial (sem solver local em JS)
- `COREMINER.P80`: envia aberturas e passante selecionados para validação e cálculo via núcleo oficial;
- `COREMINER.MASSBALANCE` / `COREMINER.SIMULATE`: chama `POST /api/simulate` ou `POST /mcp` (`run_simulation`);
- `COREMINER.HYDROCYCLONE`: chama `POST /api/simulate` em bloco `grinding.plitt_cyclone` / `classification.cyclone_battery`;
- Exportação de resultados gravada em nova aba protegida contra Formula Injection.

Ver `taskpane-client.ts` para o adaptador mínimo que consome `POST /mcp` (`Streamable HTTP`) mantendo o solver único no backend Python.
