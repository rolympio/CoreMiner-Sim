# Status Técnico — Frente de Integração Microsoft (`CoreMiner-Sim`)

**Ponto de sincronização oficial com o OpenAI Codex**

- **Data e hora:** `2026-12-21T10:20:00-03:00`
- **Worktree exclusivo:** `D:\Repos\CoreMiner-M365`
- **Branch atual:** `chore/post-merge-sync-and-p1-validation` (PR [#60](https://github.com/rolympio/CoreMiner-Sim/pull/60) em Draft, baseada em `main` `1c10efe`)
- **PR anterior:** [#57](https://github.com/rolympio/CoreMiner-Sim/pull/57) (incorporado à `main` em `c2d76c6` por decisão antecipada do mantenedor — ver `DEC-20261220-MERGES-ANTECIPADOS`; CI pós-merge `success` não equivale a aprovação de Gate)
- **Escopo modificado:** estritamente restrito a `integrations/excel/`, `integrations/microsoft/`, `integrations/copilot-studio/`, `docs/integrations/microsoft/`, `examples/microsoft/` e `tests/integrations/microsoft/` (**zero alterações em `src/coreminer/`, `science/parametros-capacidade`, PRs #51/#53/#55, `LICENSE` ou `pyproject.toml`**).

---

## 1. Rodada Atual — Correção de Segurança do Proxy & Mudança de Base do PR #57

Em atendimento integral ao parecer técnico do Codex (`Parecer-backend-PR57.md` e `Prompt-Antigravity-PR57.md`):

### Política de Segurança Aplicada no Proxy de Desenvolvimento (`integrations/excel/scripts/dev-server.mjs`)

1. **Escuta e destino estritamente loopback:** servidor vinculado exclusivamente a `127.0.0.1`; `validateBackendUrl()` rejeita na inicialização qualquer `COREMINER_API_URL` não-loopback, com credenciais, path não-raiz, query ou protocolo inválido.
2. **Validação estrita de `Host` antes de qualquer roteamento (inclusive arquivos estáticos):** autoridade comparada contra conjunto exato `{127.0.0.1:<porta>, localhost:<porta>, [::1]:<porta>}`; `Host` ausente, externo, porta incorreta ou spoofing de prefixo retornam **HTTP `400`** sem atingir o backend ou disco.
3. **Validação estrita de `Origin` em `/coreminer-api/*` antes de encaminhar:**
   - Correspondência **EXATA** de esquema (`https` em modo Excel TLS / `http` somente em prévia local), host e porta (`origin === "<scheme>://<host>"`, sem curingas `*`, sem substring e ignorando `X-Forwarded-Host`/`X-Forwarded-Proto`).
   - **Política para `Origin` ausente:**
     - **Operações `POST`:** **`Origin` obrigatório** (ausente, `null`, externo, porta divergente ou esquema divergente retornam **HTTP `403`**). Clientes Node de teste não recebem isenção por `User-Agent` — enviam explicitamente `origin` via `CoreMinerClientConfig.origin`.
     - **Operações `GET`:** `Origin` ausente é permitido **exclusivamente** nas leituras locais somente-leitura liberadas (`/api/health`, `/api/projects/example`); se `Origin` for enviado em `GET`, passa pela mesma validação exata.
   - O `Origin` validado é repassado ao backend (não descartado) e **nenhum** cabeçalho CORS irrestrito é emitido.
4. **Allowlist explícita de 5 pares `(método, rota)`** (bloqueio de encaminhamento genérico e rotas administrativas como `/api/user-models/reload` → **HTTP `403`**; método não autorizado em rota válida → **HTTP `405`**; `..`/`%2e`/query string → **HTTP `403`**):
   - `GET /api/health` — teste de conectividade e versão
   - `GET /api/projects/example` — projeto demonstrativo oficial
   - `POST /mcp` — ferramentas MCP oficiais (`inspect_dataset`, `import_dataset`, `validate_dataset`, `run_simulation`, `get_model_parameters`, etc.)
   - `POST /api/simulate` — conferência de paridade REST == MCP
   - `POST /api/export/xlsx` — exportação oficial `.xlsx`
5. **Limite de corpo (5 MB) e zero vazamento em log:** rejeição com **HTTP `413` + `Connection: close`** antes de encaminhar; tokens e conteúdos de planilhas nunca são logados.

---

## 2. Demonstração TDD (Antes → Depois) e Testes Executados

1. **Antes da correção (TDD RED):** a execução de `tests/integrations/microsoft/proxy-security.test.ts` contra o `dev-server.mjs` original (`739bbc3`) falhou nos 4 grupos de segurança (`Host` inválido, `Origin` externo/`null`/ausente/divergente, rotas administrativas `/api/user-models/reload` e destino não-loopback), comprovando que as chamadas chegavam ao servidor destino sem bloqueio.
2. **Depois da correção (TDD GREEN — todos os testes passando com contador `targetHits == beforeHits` para 100% das rejeições):**

| Comando / Suíte | Resultado Real | Evidência Observada |
|---|---|---|
| `npm run build` (`integrations/excel`) | **PASSOU (0 erros)** | Ícones 16/32/64/80 e bundle `dist/taskpane.js` gerados. |
| `npm run typecheck` (`tsc --noEmit --strict`) | **PASSOU (0 erros)** | Validado com `@types/office-js` e `@types/node`. |
| `npm run validate:manifest` | **PASSOU** | `manifest.xml` válido (HTTPS-only, pt-BR, GUID, ícones). |
| `npm test` (`excel-addin.test.ts` + `m365-manifests.test.ts` + `proxy-security.test.ts`) | **17/17 PASSED (0 falhas)** | Confirma `targetHits == beforeHits` para `Host` inválido, `Origin` externo/`null`/ausente/porta incorreta/esquema divergente/`X-Forwarded-*`, `/api/user-models/reload` (`403`), `GET /mcp` (`405`), `413` (>5 MB), destino não-loopback recusado, repasse de `Origin` validado **e modo HTTPS TLS real** com certificado efêmero (`rejectUnauthorized: true`, bloqueio de downgrade `http://` → `403`, bloqueio de `Host` forjado via TLS → `400` e bloqueio de rota administrativa sobre HTTPS). |
| `npm run test:backend` (`backend-integration.test.ts`) | **6/6 PASSED (0 falhas)** | Testes diretos (`API_BASE`) preservados + testes pelo próprio `PROXY_BASE` (HTTP e **HTTPS TLS real** contra `uvicorn` real com `COREMINER_DISABLE_USER_MODELS=1`): circuito exemplo (`12` iter, `P80 = 106,67155647799014 µm`, resíduo `2,212e-9 t/h`, 5 correntes, `MCP == REST`), 5 funções, Feed `206,9383 µm`, Underflow `NON_MONOTONIC_PASSING`, `Underflow!D16` `SUSPICIOUS_TEXT_IN_CELL` redigido, rejeições `403`/`405` e `file_path` bloqueado, **inclusive ponta a ponta sobre HTTPS TLS real**. |
| `node examples/microsoft/reproduce_audit002_via_excel_client.mjs` | **PASSOU** | `original_audit_xlsx_checked: true`, `underflow_d16_flagged_and_redacted: true`, `mcp_equals_rest: true`. |
| **GitHub Actions CI (PR #57 → `main`, SHA `32acb04`)** | **4/4 PASSED** | `core` (`1m14s`), `inventory` (`20s`), `web` (`23s`), `windows-package` (`1m41s`). |

---

## 3. Separação Honesta de Níveis de Validação

- **Validado agora (Node.js + backend Python real + proxy endurecido em HTTP e HTTPS TLS real):**
  - Comunicação HTTP/HTTPS/MCP, 5 funções do painel, paridade exata do circuito demonstrativo (`12` iter, `P80 = 106,67155647799014 µm`), Auditoria 002 (`Underflow!D16` e `NON_MONOTONIC_PASSING`), bloqueios de segurança de `Host`/`Origin`/downgrade `http://`/rotas/métodos/`file_path`.
  - Na estação Windows (`ProPlus2024Volume` Build `16.0.17932.21222`): certificado local `localhost.pem` confiado no Windows (`Invoke-WebRequest` HTTPS `200 OK`), compartilhamento SMB somente-leitura (`\\NITROV15\ExcelCatalogoCoreMiner`, contendo apenas `manifest.xml`) e catálogo registrado no Excel (`Flags=1`).
- **Ainda NÃO validado (mantido explicitamente como `PENDENTE` / `BLOQUEADO`):**
  - **Nível 6 (Excel Desktop / Office.js) = `PENDENTE`:** respostas HTTPS `200 OK` no `Invoke-WebRequest` ou no log do `uvicorn` **não provam** execução de Office.js dentro do Microsoft Excel Desktop; o Nível 6 só mudará quando houver evidência objetiva verificável de execução real do painel dentro do host Excel (leitura de intervalo via `Excel.run`, inspeção e criação de nova aba `CoreMiner_HHMMSS`).
  - Autenticação **Microsoft Entra ID** (NAA no Excel / `OAuthPluginVault` no M365 Copilot).
  - Invocação autenticada do solver a partir do **Microsoft 365 Copilot** (conta pessoal MSA no Edge não suporta Agentes Declarativos nem API Plugins).

---

## 4. Dependências Restantes do Codex (Alinhadas a `Parecer-backend-PR57.md`)

Ver detalhamento completo em `docs/integrations/microsoft/BACKEND_DEPENDENCIES.md`:
1. **CORS direto opcional (pós-MVP):** apenas se um cenário exigir acesso sem proxy — usar origens HTTPS completas com porta configuradas explicitamente e desativadas por padrão (nunca regra ampla de loopback).
2. **OAuth 2.1 / validação criptográfica de JWT Microsoft Entra ID (Gate 3):** definir tenant, `aud`, `iss` e escopos antes de qualquer exposição fora de loopback; RFC 9728 não substitui validação de token.
3. **MCP remoto / Power Platform (Gate 3):** manter `GET /mcp` → `405` (conforme spec `2025-03-26`) até testar negociação real com cliente corporativo alvo; testar importação direta de `web/openapi.json` antes de criar qualquer exportador alternativo.
4. **Deploy de rede:** garantir `COREMINER_DISABLE_USER_MODELS=1` obrigatório em qualquer ambiente de serviço.
