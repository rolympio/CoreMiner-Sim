# Status Técnico — Frente de Integração Microsoft (`CoreMiner-Sim`)

**Ponto de sincronização oficial com o OpenAI Codex**

- **Data e hora:** `2026-12-20T14:55:00-03:00` (`2026-12-20T17:55:00Z`)
- **Worktree exclusivo:** `D:\Repos\CoreMiner-M365`
- **Branch exclusiva:** `feature/excel-copilot-validation`
- **Commit base (PR #53):** `0ad91a7c94e66634b46a6c9269739552f5250a55`
- **Escopo modificado:** estritamente restrito a `integrations/excel/`, `integrations/microsoft/`, `integrations/copilot-studio/`, `docs/integrations/microsoft/`, `examples/microsoft/` e `tests/integrations/microsoft/` (**zero alterações em `src/coreminer/`, PRs #51/#53/#55, `LICENSE` ou `pyproject.toml`**).

---

## 1. Atividades Concluídas

1. **Auditoria do ambiente Microsoft real na estação:**
   - Excel Desktop verificado: `16.0.17932.21222` (**`ProPlus2024Volume`** — Office 2024 Volume). Conforme Microsoft Learn 2026, Unified Manifest (`manifest.json`) exige Microsoft 365 Build `18407.20002+` (v2501+), portanto o **Manifesto XML (`manifest.xml`)** é a arquitetura obrigatória para compatibilidade local (`\$0`, Trusted Shared Folder Catalog) e ampla compatibilidade corporativa.
   - Sessão Microsoft 365 Copilot no Edge confirmada como **conta pessoal (MSA)** com limite diário de uso; conforme Microsoft Learn, contas MSA **não** suportam criação/sideload de Agentes Declarativos com API Plugins (exigem tenant Entra ID corporativo).
2. **MVP Funcional do Excel Office.js Add-in (`integrations/excel/`):**
   - Manifesto XML instalável (`manifest.xml`) + ícones PNG oficiais (`assets/icon-{16,32,64,80}.png`) com identidade visual CoreMiner (`#1e2022`, `#4c9be0`).
   - Painel lateral Office.js acessível em pt-BR (`public/taskpane.html`, `src/taskpane.css`, `src/taskpane.ts`, `src/office-bridge.ts`) cobrindo todos os 18 requisitos: configuração de API, teste de conectividade REST+MCP, leitura de abas e seleção, inspeção inteligente, pré-visualização segura (`textContent` sem `innerHTML`), mapeamento assistido com confirmação humana obrigatória, validação granulométrica, importação rastreável, execução do solver oficial, exibição de correntes/indicadores/avisos, exportação para **nova aba** protegida contra **Excel Formula Injection** (`sanitizeCellForExcel`) e tratamento explícito de erros (`CoreMinerApiError`).
   - Preservação de 100% de retrocompatibilidade em `integrations/excel/taskpane-client.ts` (mesma assinatura `CoreMinerClientConfig` e `callCoreMinerMcpTool`).
   - 5 adaptadores das funções planejadas (`CoreMiner.InspectDataset`, `CoreMiner.P80`, `CoreMiner.MassBalance`, `CoreMiner.Hydrocyclone`, `CoreMiner.Simulate`) em `src/coreminer-functions.ts` — **zero equações científicas em JS/TS** (100% delegadas ao backend oficial).
   - Servidor de desenvolvimento local com proxy mesma origem (`scripts/dev-server.mjs`: `/coreminer-api/*` → `http://127.0.0.1:8000/*`), contornando CORS/Mixed Content no WebView2 sem modificar `src/coreminer/api.py`.
3. **Pacote Microsoft 365 Copilot & Copilot Studio:**
   - `integrations/microsoft/manifest.json` (Teams/M365 App Manifest v1.19) + ícones `color.png` (`192×192`) e `outline.png` (`32×32`) + `ai-plugin.mcp-remote.example.json` (`RemoteMCPServer` v2.4) + validador `scripts/package-m365-app.mjs` confirmando paridade 1:1 das 5 operações com `web/openapi.json`.
   - `integrations/copilot-studio/adaptive-card-human-approval.json` (Adaptive Card v1.5) e `power-automate-reference-flow.json` (templates documentais sem contratação de licenças Premium).
4. **Documentação Técnica, Segurança, Licenciamento e Demonstração Reproduzível:**
   - `docs/integrations/microsoft/{VALIDATION_MATRIX,LICENSING_AND_COSTS,SECURITY_AND_CORPORATE_PLAN,BACKEND_DEPENDENCIES,STATUS}.md`
   - `examples/microsoft/reproduce_audit002_via_excel_client.mjs` + `examples/microsoft/README.md`

---

## 2. Testes Executados e Resultados Observados

| Comando / Suíte | Resultado Real | Detalhes / Evidências |
|---|---|---|
| `npm run build` (`integrations/excel`) | **PASSOU (0 erros)** | Ícones 16/32/64/80 gerados; bundle `dist/taskpane.js` gerado via `esbuild`. |
| `npm run typecheck` (`tsc --noEmit`, `strict: true`) | **PASSOU (0 erros)** | Validado com `@types/office-js` e `@types/node`. |
| `npm run validate:manifest` | **PASSOU** | `manifest.xml` válido, HTTPS-only, pt-BR, GUID e 4 ícones PNG íntegros. |
| `node integrations/microsoft/scripts/package-m365-app.mjs` | **PASSOU** | `manifest.json` v1.19 + `declarativeAgent.json` v1.4 + `ai-plugin.json` v2.4 + 5 `operationId`s 1:1 com `web/openapi.json`. |
| `npm test` (`excel-addin.test.ts` + `m365-manifests.test.ts`) | **10/10 PASSED (`292 ms`)** | Formatação pt-BR, OWASP Formula Injection, matriz de exportação rastreável, erros mockados, manifestos e templates. |
| `npm run test:backend` (`backend-integration.test.ts`) | **5/5 PASSED (`5,66 s`)** | `uvicorn` real + proxy `/coreminer-api/*` real + 5 funções + paridade exata circuito exemplo (`12` iter, `P80 = 106,67155647799014 µm`, resíduo `2,212e-9 t/h`, 5 correntes, MCP == REST) + Feed `206,9383 µm` + Underflow `NON_MONOTONIC_PASSING` + `Underflow!D16` `SUSPICIOUS_TEXT_IN_CELL` redigido + barreiras `file_path` e `Origin: 403`. |
| `node examples/microsoft/reproduce_audit002_via_excel_client.mjs` | **PASSOU** | `original_audit_xlsx_checked: true`, `underflow_d16_flagged_and_redacted: true`, `mcp_equals_rest: true`. |
| `uv run --no-sync ruff check` e `mypy` (repositório Python) | **PASSOU (0 erros)** | Nenhuma regressão no backend Python. |

---

## 3. Decisões Arquiteturais

1. **Manifesto XML (`manifest.xml`) como alvo primário do Excel Add-in:** obrigatório para funcionar em `ProPlus2024Volume` (Build `17932`) além de M365 Desktop/Web, a custo `\$0`.
2. **Proxy mesma origem em desenvolvimento (`dev-server.mjs`):** resolve o bloqueio de CORS preflight (`OPTIONS`) do WebView2 sem tocar em `src/coreminer/api.py` nem enfraquecer validações de `Origin`/`Host`.
3. **Zero equações científicas em JS/TS:** todo cálculo (`P80`, balanço, hidrociclone, simulação) é executado no solver Python oficial.

---

## 4. Limitações e Bloqueios Reais

- **Excel Desktop sideload (Nível 6):** depende de geração/confiança local do certificado `https://localhost:3443` (`.certs/localhost.pem`) e registro manual da Pasta Compartilhada Confiável no Excel Desktop pelo mantenedor (evitamos modificar o Trusted Root Certificate Store ou compartilhamentos SMB do Windows sem autorização).
- **Microsoft 365 Copilot (Níveis 6–9):** bloqueado no ambiente atual porque a conta autenticada no Edge é **conta pessoal (MSA)** com limite diário, e Agentes Declarativos + `OAuthPluginVault` exigem **tenant corporativo Microsoft Entra ID** com upload de apps habilitado e licença M365 Copilot / Copilot Studio PAYG.
- **Autenticação Entra ID NAA (Nível 7):** exige App Registration no Entra ID (`brk-multihub://<origem>`) e validação JWT no backend.

---

## 5. Dependências Solicitadas ao Codex (Ver `BACKEND_DEPENDENCIES.md`)

1. **`CORSMiddleware` estrito em `src/coreminer/api.py`** (para chamadas diretas Excel WebView2 sem proxy, reutilizando a allowlist `COREMINER_ALLOWED_ORIGINS`, respondendo `OPTIONS` preflight).
2. **Autenticação OAuth 2.1 / Entra ID JWT + RFC 9728 (`/.well-known/oauth-protected-resource`)** antes de qualquer exposição fora de `127.0.0.1` (Gate 3).
3. **Opcional (Gate 3 `RemoteMCPServer`):** suporte a `GET /mcp` (SSE) / `Accept: text/event-stream` e `Mcp-Session-Id` caso exigido por clientes corporativos estritos.

---

## 6. Próximas Ações

1. Publicar **Draft Pull Request** da branch `feature/excel-copilot-validation` tendo como base `feature/ai-skills-and-integrations` (PR #53).
2. Quando Ricardo autorizar o teste interativo local no Excel Desktop (`ProPlus2024Volume`): gerar o certificado HTTPS local de desenvolvimento, configurar a Pasta Compartilhada Confiável com `manifest.xml` e registrar evidência real do **Nível 6 (Execução dentro do Excel Desktop via Office.js)**.
3. Coordenar com o Codex a implementação de `CORSMiddleware` + OAuth 2.1 Entra ID para destravar o **Gate 3** assim que houver tenant corporativo disponível.
