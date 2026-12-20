# CoreMiner-Sim + Microsoft Copilot Studio, Power Automate & Power BI (`integrations/copilot-studio/`)

> **Classificação honesta (Matriz de 9 Níveis):** **Nível 1–2 (Documentada e Templates de Referência criados)** — **dependente de licença corporativa Power Platform Premium / Copilot Credits**. Nenhum serviço pago foi contratado, configurado ou implantado.

---

## 1. Artefatos de Referência Incluídos

- `adaptive-card-human-approval.json`: Adaptive Card v1.5 para confirmação humana obrigatória (*Human-in-the-Loop*) no Microsoft Teams exibindo alertas de segurança (`SUSPICIOUS_TEXT_IN_CELL`), dados ausentes (ex.: pressão) e aviso científico antes de acionar o solver.
- `power-automate-reference-flow.json`: Especificação declarativa de fluxo SharePoint → `inspect_dataset` → Adaptive Card Teams → `simulate` → nova planilha `.xlsx` (sem sobrescrever o arquivo original).

---

## 2. Custos e Licenciamento (Transparência Obrigatória — 2026)

| Componente | Custo Adicional | Observação |
|---|---|---|
| **Power BI Desktop (local)** | **`\$0` (gratuito)** | Pode consumir hoje mesmo os arquivos `.xlsx` (5 abas) ou JSON (`coreminer simulate --json`) gerados pelo CoreMiner local. |
| **Power Automate Standard** | `\$0` (se já incluído em M365) | Suporta SharePoint/OneDrive/Teams; **não** suporta Custom Connector nem HTTP/Webhook. |
| **Power Automate Premium / Custom Connector** | **PAGO** | Exigido para chamar a API REST/MCP do CoreMiner a partir da nuvem Power Platform. |
| **Copilot Studio (ações externas / MCP)** | **PAGO (Copilot Credits)** | Consome ~5 Copilot Credits por ação externa/conector (mesmo com licença M365 Copilot); exige política Power Platform DLP estrita (*Business*). |

---

## 3. Desinstalação (Quando Implantado em Tenant Futuro)

1. Remover o fluxo no Power Automate e a solução exportada em Power Apps → *Solutions*.
2. Excluir o Custom Connector / conexão MCP no Copilot Studio e revogar credenciais no Entra ID.
