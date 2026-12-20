# Matriz de Licenciamento, Capacidades e Custos — Ecossistema Microsoft (2026)

**Data de referência:** 2026-12-20  
**Política do projeto:** Custo adicional **\$0,00** nesta fase. Nenhuma assinatura, crédito Azure, Power Platform Premium ou tenant pago foi contratado.

---

## 1. Ambiente Local Efetivamente Verificado na Estação

- **Excel Desktop instalado:** `C:\Program Files\Microsoft Office\Root\Office16\EXCEL.EXE`
- **Versão / Produto:** `16.0.17932.21222` — **`ProPlus2024Volume`** (Office 2024 Volume / Perpétuo)
- **Microsoft 365 Copilot (Edge):** sessão autenticada em **perfil pessoal (MSA)**, sujeita a limite diário de uso (nova tentativa indicada às 21h na auditoria anterior).
- **Ferramentas CLI:** Node.js `v26.13.1`, npm `11.20.0`, Python `3.12.10` (`uv`). CLIs `teamsapp` / `atk` / `yo` não instalados globalmente.

---

## 2. O Que Funciona por Tipo de Conta e Licença (Microsoft Learn 2026)

| Capacidade | Conta Pessoal (MSA) | Office `ProPlus2024Volume` (Local Atual) | M365 Corporativo (Entra ID, sem Copilot) | M365 Copilot (`\$30/u/m`) | Copilot Studio PAYG |
|---|---|---|---|---|---|
| **Excel Add-in via `manifest.xml` (Pasta Compartilhada)** | Sim (Excel Web/Desktop) | **SIM (`\$0`)** | **SIM (`\$0`)** | **SIM** | N/A |
| **Excel Add-in via Unified Manifest (`manifest.json`)** | Não | **NÃO** (exige M365 Build `18407.20002+` / v2501+) | Sim (v2501+) | Sim (v2501+) | N/A |
| **Nested App Authentication (NAA / MSAL.js)** | Sim (requer App Registration Entra ID) | Parcial (depende de build + registro SPA `brk-multihub://`) | **SIM (GA)** | **SIM (GA)** | N/A |
| **Declarative Agent + API Plugin (M365 Copilot)** | **NÃO SUPORTADO** | **NÃO SUPORTADO** | Só via PAYG | **SIM (nativo)** | **SIM (Copilot Credits)** |
| **Remote MCP Server + `OAuthPluginVault`** | **NÃO SUPORTADO** | **NÃO SUPORTADO** | Só via PAYG | **SIM** | **SIM (Copilot Credits)** |
| **Power Automate Custom Connector / HTTP** | Não | Não | **PAGO (Premium)** | **PAGO (Premium)** | **PAGO (Premium)** |
| **Power BI Desktop (arquivos `.xlsx` / JSON locais)** | **SIM (`\$0`)** | **SIM (`\$0`)** | **SIM (`\$0`)** | **SIM (`\$0`)** | N/A |

---

## 3. Conclusões Estratégicas Custo-Zero

1. **Caminho imediato funcional (`\$0`):** **Excel Office.js Add-in (`integrations/excel/manifest.xml`)** via sideload em Pasta Compartilhada Confiável no `ProPlus2024Volume`, conectado ao backend local via proxy mesma origem (`https://localhost:3443/coreminer-api` → `http://127.0.0.1:8000`).
2. **Caminho corporativo (Gate 3 — exige tenant autorizado):** Declarative Agent (`manifest.json` + `declarativeAgent.json` + `ai-plugin.json`) + Entra ID `OAuthPluginVault` + Excel NAA (`brk-multihub://<origem>`). **Não** contratar Azure/M365 sem aprovação expressa do mantenedor.
3. **Preview evitada como base única:** *Copilot Skills for Excel* (Preview) e *Python in Excel* (sem rede local) não são usadas como dependência de produção.
