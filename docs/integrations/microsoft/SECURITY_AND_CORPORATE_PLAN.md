# Segurança e Plano de Integração Corporativa Microsoft — CoreMiner-Sim

**Data:** 2026-12-20 | **Branch:** `feature/excel-copilot-validation`

---

## 1. Controles de Segurança Preservados (Invioláveis)

Todas as integrações Microsoft preservam integralmente os controles endurecidos pelo Codex no núcleo oficial (`0ad91a7`), **sem enfraquecer nenhuma barreira**:

| Controle | Implementação / Preservação na Frente Microsoft |
|---|---|
| **Excel Formula Injection** | `sanitizeCellForExcel()` em `integrations/excel/src/formatters.ts` prefixa `=`/`+`/`-`/`@`/`\t`/`\r`/`\n` (inclusive após espaços) com `'` em toda célula textual exportada para nova aba; exportações `.xlsx` do backend mantêm `cell.data_type = "s"`. |
| **CSV Injection** | Exportações `.csv` delegadas ao backend `coreminer.spreadsheet.to_csv()` (escape OWASP completo). |
| **Dados externos não confiáveis & XSS** | Painel lateral Office.js renderiza pré-visualizações e alertas estritamente via `textContent` (zero `innerHTML` com texto de planilha; zero `onclick=` inline para CSP estrita). |
| **Detecção de Prompt Injection (`Underflow!D16`)** | O cliente chama `inspect_dataset` no backend; alertas `SUSPICIOUS_TEXT_IN_CELL` aparecem em banner `role="alert"` e o texto malicioso permanece redigido na prévia (`[TEXTO SUSPEITO REDIGIDO — VER SECURITY_WARNINGS]`). |
| **Bloqueio de `file_path` no MCP HTTP** | O cliente Excel envia exclusivamente `file_base64` (nunca `file_path`); o backend continua bloqueando `file_path` sobre HTTP (`allow_file_path=False`). |
| **Bloqueio de `user_models` (`exec()`)** | O backend bloqueia `user_models` via `ContextVar` em `/mcp`, e o guia exige `COREMINER_DISABLE_USER_MODELS=1` no servidor inteiro. |
| **Validação de `Host` e `Origin`** | Não alteramos `src/coreminer/api.py`. O proxy local `dev-server.mjs` valida `Host` (inclusive estáticos) contra autoridades loopback exatas com porta, exige `Origin` exato de mesma origem em todo `POST` (rejeitando `null`, ausente, externo, porta/esquema divergente e ignorando `X-Forwarded-*`), restringe `GET` sem `Origin` apenas a `/api/health` e `/api/projects/example`, aplica allowlist estrita de 5 pares `(método, rota)`, bloqueia endpoints administrativos (`/api/user-models/reload`), limita corpo a 5 MB e repassa `Origin` validado ao backend sem emitir CORS irrestrito. |
| **Limites de tamanho & Zip-Bomb** | O backend impõe limite de 2 MB, verificação ZIP (`validate_xlsx_zip`) e corpo HTTP <= 5 MB. |
| **Confirmação humana obrigatória** | Formulário do Task Pane exige marcação explícita do checkbox de confirmação de mapeamento/unidades; template Teams usa `adaptive-card-human-approval.json`. |
| **Preservação da planilha original** | Leituras são somente-leitura (`getSelectedRange`/`getUsedRangeOrNullObject`); exportação cria **nova aba** (`CoreMiner_HHMMSS`). |

---

## 2. Plano de Implantação Corporativa em 3 Fases (Aguardando Autorização + Gate 3)

### Fase A — Desenvolvimento Local (`\$0`, Executável Hoje)
- Backend CoreMiner local (`127.0.0.1:8000`, `COREMINER_DISABLE_USER_MODELS=1`).
- Excel Desktop `ProPlus2024Volume` + `manifest.xml` via Pasta Compartilhada Confiável + `dev-server.mjs` HTTPS (`https://localhost:3443`).
- Testes automatizados com mocks, backend real e planilhas sintéticas da Auditoria 002.

### Fase B — Piloto em Tenant Corporativo Microsoft Entra ID (Gate 3)
1. **Backend endurecido (dependência Codex — ver `BACKEND_DEPENDENCIES.md`):** validação de JWT Entra ID (OAuth 2.1 + RFC 9728), `CORSMiddleware` com allowlist explícita, TLS 1.3 via reverse proxy/gateway corporativo, auditoria de acesso sem logar teores/massas confidenciais.
2. **Excel Add-in com NAA:** registrar SPA no Entra ID com redirect URI `brk-multihub://<dominio-corporativo>` (apenas origem, sem subpath) + URI de fallback web (`https://<dominio>/auth.html`) + `@azure/msal-browser` (`createNestablePublicClientApplication`).
3. **Microsoft 365 Copilot Declarative Agent:** preencher `manifest.json` + `ai-plugin.json` com `OAuthPluginVault` (`reference_id`) via Microsoft 365 Agents Toolkit e distribuir via **M365 Admin Center → Integrated Apps** para grupo piloto restrito.
4. **Conformidade Microsoft Purview / DLP:** respeitar rótulos de sensibilidade e permissões do usuário em SharePoint/OneDrive/Teams; zero indexação indiscriminada; nenhuma transferência de dados industriais para serviços externos não autorizados.

### Fase C — Oferta Corporativa / Produção
- Condicionada obrigatoriamente ao fechamento de:
  - `docs/licensing/RELEASE-GATES.md` (Licença Comercial + CLA);
  - Validação científica com dados reais autorizados (Tier 3) quando aplicável;
  - Aprovação formal dos Gates 3, 5, 6 e 7 pelo consultor e pelo mantenedor.
