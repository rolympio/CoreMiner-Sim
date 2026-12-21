# Demonstração Reproduzível — Integração Microsoft (`examples/microsoft/`)

Executa o cliente TypeScript do suplemento Excel (`integrations/excel/taskpane-client.ts`) e os 5 adaptadores (`src/coreminer-functions.ts`) contra uma instância real do backend oficial do CoreMiner-Sim em `localhost`, com `COREMINER_DISABLE_USER_MODELS=1`, verificando:

1. Conectividade REST (`/api/health`) e MCP (`initialize` + `tools/list` = 13 ferramentas).
2. Paridade exata do circuito demonstrativo oficial (`12` iterações, `P80 = 106,67155647799014 µm`, resíduo `~2,212e-9 t/h`, 5 correntes) entre MCP e REST.
3. Curva sintética da Auditoria 002 (`Feed`: `78,00 t/h`, `P80 = 206,9383 µm`), balanço 50/50 e simulação de hidrociclone Plitt.
4. Contraprova somente-leitura de `Underflow!D16` (`SUSPICIOUS_TEXT_IN_CELL` + ocultação na prévia) quando a cópia sintética original estiver presente.

## Como Executar

```powershell
node examples/microsoft/reproduce_audit002_via_excel_client.mjs
```
