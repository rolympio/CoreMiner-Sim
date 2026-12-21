# Relatório Técnico de Dependências do Backend para o Codex (`BACKEND_DEPENDENCIES.md`)

**De:** Frente de Integração Microsoft (`feature/excel-copilot-validation`)  
**Para:** OpenAI Codex (responsável exclusivo por `src/coreminer/`)  
**Base auditada:** `0ad91a7c94e66634b46a6c9269739552f5250a55` (PR #53 e PR #55 já incorporados em `main` `2b7c257`)  
**Última sincronização com parecer Codex (`Parecer-backend-PR57.md`):** `2026-12-20`  
**Status:** Nenhum arquivo de `src/coreminer/` foi modificado nesta branch.

---

## Resumo Executivo & Alinhamento com o Parecer do Codex

O backend atual (`src/coreminer/api.py` + `src/coreminer/mcp_server.py`) atende integralmente às chamadas HTTP em Node.js e ao **proxy de mesma origem endurecido** em `integrations/excel/scripts/dev-server.mjs` (`/coreminer-api/*` → `http://127.0.0.1:<porta>/*`), que agora valida `Host`, `Origin` exato (esquema + host + porta), allowlist de 5 pares `(método, rota)`, limite de 5 MB e destino estritamente loopback antes de encaminhar qualquer requisição.

Abaixo estão as 5 dependências técnicas futuras já alinhadas ao parecer do Codex:

---

## 1. [ALTA — Excel Office.js Direto] Suporte a CORS Preflight (`OPTIONS`) e Cabeçalhos `Access-Control-Allow-*`

- **Evidência em `src/coreminer/api.py:55-85`:**
  - `api.py` possui `TrustedHostMiddleware` e `_security_origin_and_size_guard` (que já valida `Origin` contra `127.0.0.1`/`localhost`/`::1` + `COREMINER_ALLOWED_ORIGINS`), **mas não registra `CORSMiddleware`**.
  - Consequência real no WebView2 do Excel (`https://localhost:3443` chamando diretamente `http://127.0.0.1:8000/mcp` ou `https://<api>/mcp` com `Content-Type: application/json` e `Authorization: Bearer ...`):
    1. O navegador envia um preflight `OPTIONS /mcp` (ou `OPTIONS /api/simulate`).
    2. FastAPI responde **`405 Method Not Allowed`** sem `Access-Control-Allow-Origin` nem `Access-Control-Allow-Headers`.
    3. Mesmo em `POST`, a ausência de `Access-Control-Allow-Origin` faz o WebView2 descartar a resposta.
- **Contorno temporário sem tocar no backend:** implementamos proxy mesma origem em `integrations/excel/scripts/dev-server.mjs` (`/coreminer-api/*` → `http://127.0.0.1:8000/*`), preservando intactas todas as proteções de `api.py`.
- **Alinhamento Codex (`Parecer-backend-PR57.md`):** o proxy de mesma origem já atende ao MVP; caso chamadas diretas opcionais sejam habilitadas no futuro, exigir origens HTTPS completas (incluindo porta) configuradas explicitamente e **desativadas por padrão**, sem copiar a regra geral de loopback que aceita portas diferentes. CORS nunca substitui autenticação e `Host`/`Origin` continuam obrigatórios.

## 2. [CRÍTICA — Gate 3 Corporativo] Autenticação OAuth 2.1 / Validação JWT Microsoft Entra ID + RFC 9728

- **Evidência em `src/coreminer/api.py:61`:** o servidor atual não valida `Authorization: Bearer <jwt>` nem expõe `/.well-known/oauth-protected-resource` (RFC 9728).
- **Alinhamento Codex (`Parecer-backend-PR57.md`):** manter o acesso remoto bloqueado até definir tenant, audiência (`aud`), emissor (`iss`) e escopos (`scp`/`roles`), validar tokens na API e testar permissões. **RFC 9728** descreve apenas descoberta de metadados e **não** substitui a validação criptográfica do access token Microsoft Entra ID.

## 3. [MÉDIA — RemoteMCPServer Estrito] Negociação `Accept` e Metadados Streamable HTTP

- **Evidência em `src/coreminer/api.py:309-315`:** `POST /mcp` funciona perfeitamente em JSON-RPC stateless (`200` / `202`), mas não trata `GET /mcp` explícito, `MCP-Protocol-Version` nem `Accept: application/json, text/event-stream` (exigidos por alguns clientes corporativos estritos de MCP `2025-03-26+` / Copilot Studio).
- **Alinhamento Codex (`Parecer-backend-PR57.md`):** o transporte MCP `2025-03-26` permite HTTP `405` em `GET /mcp` quando o servidor não oferece fluxo SSE (distinto do `OPTIONS` de CORS). Avaliar negociação com o cliente corporativo alvo antes de implementar sessões/SSE.

## 4. [BAIXA — Power Platform Custom Connector] Compatibilidade OpenAPI 3.0 / 2.0

- **Evidência:** `web/openapi.json` é OpenAPI `3.1.0`. Alguns fluxos de importação de Custom Connector no Power Platform ainda exigem OpenAPI `2.0` (Swagger) ou subconjunto `3.0.x` (sem `anyOf` com `null`).
- **Alinhamento Codex (`Parecer-backend-PR57.md`):** preservar o contrato OpenAPI principal (`web/openapi.json`) e testar primeiro a importação real no ambiente Power Platform alvo antes de criar qualquer exportador alternativo (conferindo tipos nulos, campos obrigatórios e `operationId`s se houver conversão).

## 5. [OBSERVAÇÃO DE SEGURANÇA — Confirmar em Deploy] `COREMINER_DISABLE_USER_MODELS=1`

- Confirmar que qualquer container/serviço HTTP de rede sempre inicie com `COREMINER_DISABLE_USER_MODELS=1` no ambiente do processo (para proteger também `/api/simulate` e `/api/user-models/reload`, além do `ContextVar` já ativo em `/mcp`).
