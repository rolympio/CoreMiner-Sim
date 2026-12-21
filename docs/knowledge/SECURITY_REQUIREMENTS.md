---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Requisitos de Segurança Corporativa, Privacidade e Licenciamento

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** `src/coreminer/api.py`, `desktop.py`, `user_models.py`, `spreadsheet.py`, `template.py`, `mapping.py`, `coreminer.spec`, `installer/coreminer.iss`, `.github/workflows/*.yml`, `LICENSE`, `LICENSING.md`, `docs/licensing/*.md`.

---

## 1. Superfície de Segurança Atual (Desktop Local)

| Controle | Estado Atual | Evidência / Lacuna |
|---|---|---|
| Bind de rede | Apenas `127.0.0.1` + `TrustedHostMiddleware(["127.0.0.1", "localhost"])` | `desktop.py:17,80`, `api.py:35-36` |
| Autenticação / CORS | **Inexistentes** (modelo mono-usuário local) | `api.py:35`; `POST /api/user-models/reload` vulnerável a simple-request CSRF local |
| Limite de upload | `MAX_BYTES = 2_000_000` (2 MB) em CSV/XLSX e base64 | `spreadsheet.py:17`, `mapping.py:51`, `api.py:186,193` |
| Proteção Zip-Bomb / OOM | `spreadsheet.py:40` limita `_MAX_ROWS = 200`, mas **`mapping.py:63` e `template.py:225` NÃO têm `max_row`/`max_col` nem `book.close()`** | Vulnerabilidade de expansão de memória em `.xlsx` < 2 MB |
| Proteção XXE | `defusedxml>=0.7.1` em `pyproject.toml:9` | Não listado em `hiddenimports` do `coreminer.spec` nem testado no `smoke_exe.py` |
| Formula / CSV Injection | `.xlsx` (`spreadsheet.py:197`) protegido (`data_type="s"`); `.csv` (`:212`) parcial (falta `\t`, `\r`, espaço inicial); **`template.py:157-192` VULNERÁVEL** (não força `data_type="s"`) | Correção obrigatória antes de expor via API/IA |
| Execução de código (`user_models.py`, plugins) | `exec()` sem sandbox com acesso total à máquina (`user_models.py:3,208`); plugins via `entry.load()` sem assinatura | **Bloqueante para cloud/MCP multi-tenant** |
| DoS de CPU | `POST /api/design/grinding` síncrono (segundos–minutos) sem timeout, fila nem rate-limiting | `api.py:162-170` |
| Cadeia de suprimentos e instalador | `ruff S` (Bandit), `pip-audit`, `npm audit --audit-level=high` no CI; **sem Code Signing no `.exe` Windows**; Actions sem pin por SHA | `ci.yml`, `release.yml`, `README.md:23` |

---

## 2. Requisitos Obrigatórios para o CoreMiner AI Integration (Go-Live Corporativo)

Dados de plantas minerais (teores, curvas de liberação, geometalurgia, balanços de massa, reservas NI 43-101/JORC e CAPEX/OPEX) são **informação confidencial e potencialmente privilegiada de mercado**. Qualquer integração com IA corporativa deve cumprir obrigatoriamente:

1. **Identidade e Controle de Acesso (IAM):**
   - **OAuth 2.0 / OIDC via Microsoft Entra ID** (SSO corporativo) com fluxo **On-Behalf-Of (OBO)** no M365 Copilot / Excel Add-in (NAA + MSAL.js), propagando a identidade real do engenheiro.
   - **RBAC por papel e unidade/mina** (`Viewer`, `ProcessEngineer`, `ModelAdmin`, `Auditor`), segregando projetos exploratórios de modelos calibrados.
2. **Isolamento Multi-Tenant e Bloqueio de RCE:**
   - **Desabilitação obrigatória (`hard kill-switch`) de `user_models.py` (`exec()`) e carregamento dinâmico de plugins** em qualquer API REST remota, MCP remoto ou container compartilhado.
   - Isolamento estrito de armazenamento, filas e cache por `tenant_id`, criptografia TLS 1.3 em trânsito e AES-256 em repouso (suporte a CMK / Azure Key Vault).
3. **Privacidade em LLMs e Zero-Data-Retention (ZDR):**
   - Contratos e configuração técnica **ZDR / não-treinamento** (ex.: Azure OpenAI / Microsoft Foundry no tenant do cliente com opt-out de *abuse monitoring* onde elegível, ou operação **100% air-gapped** via Ollama/vLLM local + MCP `stdio`).
   - **Minimização de dados (DLP):** planilhas pesadas são processadas no backend por `dataset_id`/`project_id`; enviar ao LLM apenas cabeçalhos/amostra mínima (padrão `SheetView` de `docs/importacao-excel.md:43-80`) com consentimento explícito por envio no modo nuvem.
4. **Defesa contra Indirect Prompt Injection (Planilhas & JSON):**
   - Nomes de projetos, espécies, equipamentos, células de texto de `.xlsx`/`.csv` e `warnings` são tratados como **entrada não confiável**: validação estrita por Pydantic (`extra="forbid"`), delimitação estrutural nas respostas MCP, sanitização de fórmulas em todas as exportações (`spreadsheet.py` + `template.py`) e **confirmação humana explícita (*Human-in-the-Loop*)** antes de aplicar importações, recalibrar modelos ou gravar/compartilhar relatórios.
5. **Resiliência, Limites e Auditoria:**
   - Fila assíncrona (`202 Accepted` + status/cancelamento) e timeout rígido para otimização CCDS e varreduras em lote; `max_row`/`max_col` + checagem de taxa de descompressão ZIP no parser `openpyxl`; rate-limiting por usuário/tenant.
   - Trilha de auditoria *append-only* (SIEM: `timestamp`, `tenant_id`, `user_oid`, `tool`, `project_sha256`, `model_version`, `status`, `elapsed_ms`), **sem registrar teores, massas ou payloads sensíveis em texto claro nos logs**.

---

## 3. Implicações de Licenciamento (`MIT` vs `AGPL-3.0-only` + Licença Comercial)

- **Baseline publicado (`v0.1.0`–`v0.3.0`, commit `53c003c`):** licença **MIT** (irrevogável para essas versões).
- **Estado atual em `origin/main` (`6469e75`):** `LICENSE`, `pyproject.toml` e `README.md` trazem candidato **AGPL-3.0-only** (ainda marcando `version = "0.3.0"`), porém `LICENSING.md` e `docs/licensing/RELEASE-GATES.md` mantêm o status **`BLOCKED FOR RELEASE`** até fechamento de titularidade/proveniência IA, SBOM Windows completa e verificação das 50 dependências Python (`UNVERIFIED` em `docs/licensing/dependencies-python.csv`).
- **Impacto crítico para CoreMiner AI Integration:**
  1. Sob **AGPL-3.0-only** (Seção 13), qualquer API REST, MCP Server ou backend de Copilot modificado e exposto em rede obriga a disponibilização integral do Código-Fonte Correspondente aos usuários remotos.
  2. Grandes mineradoras frequentemente possuem políticas de compliance/OSPO que restringem software AGPL em servidores internos ou integrações M365.
  3. **Recomendação:** fechar os `RELEASE-GATES.md`, incrementar versão candidata para `v0.4.0` (nunca republicar `0.3.0` sob AGPL), e finalizar a revisão jurídica da **Licença Comercial + CLA** antes de oferecer CoreMiner AI Integration (API/MCP/M365 Copilot) comercialmente a clientes corporativos.
