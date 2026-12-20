# Relatório Técnico de Dependências do Backend para o Codex (`BACKEND_DEPENDENCIES.md`)

**De:** Frente de Integração Microsoft (`feature/excel-copilot-validation`)  
**Para:** OpenAI Codex (responsável exclusivo por `src/coreminer/`)  
**Base auditada:** `0ad91a7c94e66634b46a6c9269739552f5250a55`  
**Status:** Nenhum arquivo de `src/coreminer/` foi modificado nesta branch.

---

## Resumo Executivo

O backend atual (`src/coreminer/api.py` + `src/coreminer/mcp_server.py`) atende integralmente às chamadas HTTP em Node.js e ao nosso proxy mesma origem em desenvolvimento (`/coreminer-api/*` → `http://127.0.0.1:8000/*`). Porém, para permitir chamadas **diretas do navegador / WebView2 do Excel** (sem proxy) e **implantação corporativa no Microsoft 365 Copilot (Gate 3)**, identificamos **5 necessidades técnicas precisas** no backend:

---

## 1. [ALTA — Excel Office.js Direto] Suporte a CORS Preflight (`OPTIONS`) e Cabeçalhos `Access-Control-Allow-*`

- **Evidência em `src/coreminer/api.py:55-85`:**
  - `api.py` possui `TrustedHostMiddleware` e `_security_origin_and_size_guard` (que já valida `Origin` contra `127.0.0.1`/`localhost`/`::1` + `COREMINER_ALLOWED_ORIGINS`), **mas não registra `CORSMiddleware`**.
  - Consequência real no WebView2 do Excel (`https://localhost:3443` chamando diretamente `http://127.0.0.1:8000/mcp` ou `https://<api>/mcp` com `Content-Type: application/json` e `Authorization: Bearer ...`):
    1. O navegador envia um preflight `OPTIONS /mcp` (ou `OPTIONS /api/simulate`).
    2. FastAPI responde **`405 Method Not Allowed`** sem `Access-Control-Allow-Origin` nem `Access-Control-Allow-Headers`.
    3. Mesmo em `POST`, a ausência de `Access-Control-Allow-Origin` faz o WebView2 descartar a resposta.
- **Contorno temporário sem tocar no backend:** implementamos proxy mesma origem em `integrations/excel/scripts/dev-server.mjs` (`/coreminer-api/*` → `http://127.0.0.1:8000/*`), preservando intactas todas as proteções de `api.py`.
- **Solicitação ao Codex (quando oportuno):** adicionar `CORSMiddleware` estrito em `api.py` **reaproveitando exatamente a mesma allowlist restrita de `_is_allowed_origin`** (`allow_origins` explícito, nunca `*` com credenciais, `allow_methods=["GET", "POST", "OPTIONS"]`, `allow_headers=["Content-Type", "Authorization", "MCP-Protocol-Version"]`).

## 2. [CRÍTICA — Gate 3 Corporativo] Autenticação OAuth 2.1 / Validação JWT Microsoft Entra ID + RFC 9728

- **Evidência em `src/coreminer/api.py:61`:** o servidor atual não valida `Authorization: Bearer <jwt>` nem expõe `/.well-known/oauth-protected-resource` (RFC 9728).
- **Necessidade para M365 Copilot (`OAuthPluginVault`) e Excel NAA:**
  - Antes de qualquer exposição fora de `127.0.0.1`, validar assinatura JWKS, `iss`, `aud` e escopos (`scp`/`roles`) do Microsoft Entra ID quando `COREMINER_AUTH_MODE=entra` (mantendo modo `localhost` sem auth exclusivamente quando vinculado a `127.0.0.1`).
  - Expor `WWW-Authenticate` + metadados RFC 9728 para clientes `RemoteMCPServer`.

## 3. [MÉDIA — RemoteMCPServer Estrito] Negociação `Accept` e Metadados Streamable HTTP

- **Evidência em `src/coreminer/api.py:309-315`:** `POST /mcp` funciona perfeitamente em JSON-RPC stateless (`200` / `202`), mas não trata `GET /mcp` explícito, `MCP-Protocol-Version` nem `Accept: application/json, text/event-stream` (exigidos por alguns clientes corporativos estritos de MCP `2025-03-26+` / Copilot Studio).
- **Recomendação:** manter `POST /mcp` stateless compatível com clientes JSON simples (como nosso cliente Excel) e avaliar SSE/sessões ou extra `coreminer[mcp]` somente ao entrar na fase de OAuth remoto.

## 4. [BAIXA — Power Platform Custom Connector] Compatibilidade OpenAPI 3.0 / 2.0

- **Evidência:** `web/openapi.json` é OpenAPI `3.1.0`. Alguns fluxos de importação de Custom Connector no Power Platform ainda exigem OpenAPI `2.0` (Swagger) ou subconjunto `3.0.x` (sem `anyOf` com `null`).
- **Recomendação:** quando o Gate 3 incluir Copilot Studio / Power Automate, adicionar um script auxiliar de exportação OpenAPI compatível sem alterar o contrato principal.

## 5. [OBSERVAÇÃO DE SEGURANÇA — Confirmar em Deploy] `COREMINER_DISABLE_USER_MODELS=1`

- Confirmar que qualquer container/serviço HTTP de rede sempre inicie com `COREMINER_DISABLE_USER_MODELS=1` no ambiente do processo (para proteger também `/api/simulate` e `/api/user-models/reload`, além do `ContextVar` já ativo em `/mcp`).
