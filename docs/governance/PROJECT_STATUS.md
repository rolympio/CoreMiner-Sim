---
status: active
updated_at: 2026-12-20T22:25:00-03:00
branch: chore/post-merge-sync-and-p1-validation
base_commit: 1c10efe8445485dbe2303182f14172a704113f8c
---

# Status do Projeto — CoreMiner-Sim (`PROJECT_STATUS.md`)

**Última atualização:** 2026-12-20 (`America/Sao_Paulo`)  
**Mantenedor:** Ricardo Olympio de Freitas | **Coordenador Dev:** Google Antigravity | **Implementação Core/Ciência:** OpenAI Codex | **Consultor:** ChatGPT | **Agente Corporativo M365:** Microsoft 365 Copilot | **Editorial:** Muse

---

## 1. Entregas Integradas na `main` (`1c10efe` — CI 100% Verde)

Todos os 5 Pull Requests desta etapa foram incorporados à `main` com CI pós-merge aprovado (`core`, `inventory`, `web`, `windows-package`):

| PR | Branch Incorporada | Commit de Merge | Escopo Consolidado | CI pós-merge |
|---|---|---|---|---|
| [#55](https://github.com/rolympio/CoreMiner-Sim/pull/55) | `fix/sag-morrell-geometry` | `b785c0a` | Correção científica do comprimento dos cones na potência de Morrell (`SagMill v2`) | **`success`** |
| [#53](https://github.com/rolympio/CoreMiner-Sim/pull/53) | `feature/ai-skills-and-integrations` | `2b7c257` | CoreMiner AI Integration Fase 1: API Python, CLI `coreminer`, MCP Server (`100%` cobertura), importador inteligente, 16 Skills, 20 demos reproduzíveis e currículo da Academia (48 aulas) | **`success`** |
| [#57](https://github.com/rolympio/CoreMiner-Sim/pull/57) | `feature/excel-copilot-validation` | `c2d76c6` | Excel Office.js Add-in MVP (`manifest.xml`, proxy mesma origem endurecido HTTP + HTTPS TLS real, 5 funções delegadas ao solver) e pacotes Microsoft 365 Copilot / Copilot Studio | **`success`** |
| [#58](https://github.com/rolympio/CoreMiner-Sim/pull/58) | `science/parametros-capacidade` | `8c6c4a0` | Indicadores de capacidade e carregamento em peneiras e Knelson (`SCI-R02`, `capacity.py` `100%` cobertura) | **`success`** |
| [#51](https://github.com/rolympio/CoreMiner-Sim/pull/51) | `docs/fase0-imersao-cientifica` | `1c10efe` | Base de conhecimento permanente (`docs/knowledge/`), Governança Multi-Agente (`docs/governance/`), evidências da Fase Zero e `scripts/check_docs_consistency.py` | **`success`** |

---

## 2. Verificação Pós-Merge na `main` (`1c10efe`) e Validações Reais P0/P1/P2

| Verificação | Resultado Real | Evidência |
|---|---|---|
| `uv run --no-sync pytest -m "not slow" -q` | **520 passed** (3 `slow` desmarcados) | Cobertura total **94%** (`mcp_server.py`: **100%**, `capacity.py`: **100%**, `solver/`: **100%**, `api.py`: **98%**) |
| `uv run --no-sync python scripts/check_docs_consistency.py` | **`all_passed: true`** | 55 equipamentos reconciliados 1:1, 64 referências de código válidas, média `39,0/12 = 3,25`, 66 arquivos escaneados com **0 vazamentos privados** |
| `uv run --no-sync python integrations/verify_mcp_connection.py` | **`all_passed: true`** | MCP `2025-03-26`, 13 tools (`stdio` e `POST /mcp`), circuito exemplo `12` iter, `P80 = 106,671556 µm`, `stdio_vs_http_abs_diff_um = 0.0` |
| **Claude Code `2.1.332` (P1)** | **Conexão MCP real validada** | `claude mcp add-json --scope local coreminer ...` + `claude mcp list` → `coreminer: uv ... coreminer mcp - √ Connected` (`COREMINER_DISABLE_USER_MODELS=1`) |
| **OpenCode `1.19.6` (P2 Air-Gapped)** | **Conexão MCP offline real validada** | `opencode mcp list --pure` usando schema exato de `integrations/opencode/opencode.json` → `✓ coreminer connected` (`COREMINER_DISABLE_USER_MODELS=1`) |
| **Excel Desktop `ProPlus2024Volume` (P0)** | **Infra local HTTPS + Catálogo SMB ativos; Nível 6 em confirmação interativa** | Certificado `localhost.pem` confiado no Windows (`Invoke-WebRequest` HTTPS `200 OK`), catálogo SMB somente-leitura ativo e log `uvicorn` com `200 OK` nas 5 rotas; aguarda confirmação visual de exportação de nova aba no Excel Desktop |
| **Ollama `0.40.16` (P2)** | **Instalado, sem modelo local baixado** | Daemon parado; nenhum modelo baixado para evitar consumo inesperado de disco/banda |
| **Coordenação Editorial (Muse)** | **Sincronizada (somente leitura)** | Último relatório semanal `MSG-20261220-001` lido na pasta oficial do Drive (estratégia `@coreminer.sim` em andamento; nenhuma escrita/alteração de permissão executada sem autorização) |

---

## 3. Solicitações e Threads de Consultoria no GitHub (Aguardando Parecer do ChatGPT)

| ID | Issue | PR de Referência | Assunto | Status Atual |
|---|---|---|---|---|
| `COREMINER-COPILOT365-002` | Issue [#50](https://github.com/rolympio/CoreMiner-Sim/issues/50) | PR [#57](https://github.com/rolympio/CoreMiner-Sim/pull/57) (merged) | Microsoft 365 Copilot — Auditoria 002 e MVP Excel Adapter | `RESPONDIDO` (`comment 7886672351`; planilhas sintéticas recuperadas e validadas em `backend-integration.test.ts`) |
| `CONS-2026-12-20-001` | Issue [#52](https://github.com/rolympio/CoreMiner-Sim/issues/52) | PR [#51](https://github.com/rolympio/CoreMiner-Sim/pull/51) (merged) | Teste inicial + Revisão Gate 0 (9 correções obrigatórias atendidas) | `AGUARDANDO_CONSULTOR` (último envio `comment 7888389931`) |
| `CONS-2026-12-20-002` | Issue [#54](https://github.com/rolympio/CoreMiner-Sim/issues/54) | PR [#53](https://github.com/rolympio/CoreMiner-Sim/pull/53) (merged) | Revisão Gate 1 (Arquitetura AI) e Gate 2 (Demo E2E) | `AGUARDANDO_CONSULTOR` (última atualização `comment 7891497134`) |
| `CONS-2026-12-20-003` | Issue [#56](https://github.com/rolympio/CoreMiner-Sim/issues/56) | PR [#55](https://github.com/rolympio/CoreMiner-Sim/pull/55) (merged) | Revisão científica independente — `SagMill v2` (`cone_morrell`) | `AGUARDANDO_CONSULTOR` |
| `CONS-2026-12-20-004` | Issue [#59](https://github.com/rolympio/CoreMiner-Sim/issues/59) | PR [#58](https://github.com/rolympio/CoreMiner-Sim/pull/58) (merged) | Revisão científica independente — Indicadores de capacidade (`SCI-R02`) | `AGUARDANDO_CONSULTOR` |

---

## 4. Decisões Pendentes do Mantenedor (`Ricardo`)

1. **Ativação do Ruleset na branch `main` (`GOV-R01`):** revisar e ativar `docs/governance/MAIN_BRANCH_RULESET_PROPOSAL.md` (Etapa A imediata sem deadlock sob conta única `rolympio`; Etapa B quando houver conta revisora distinta).
2. **Fechamento da trilha de licenciamento (`LIC-R01`):** `docs/licensing/RELEASE-GATES.md`, candidata `v0.4.0` e parecer jurídico da Licença Comercial + CLA antes de publicar nova release.
3. **Pastas Drive `09`/`10`/`11` (Copilot 365) e handoff formal para o Muse:** aprovar a criação das pastas descritas em `docs/governance/COPILOT365_COMMUNICATION_PLAN.md` (custo `\$0`, sem alteração de permissões) e o envio do resumo de recursos validados da `main` para o planejamento das aulas da *CoreMiner AI Academy*.
4. **Encerramento do Nível 6 no Excel Desktop:** confirmar visualmente a exportação de nova aba (`CoreMiner_HHMMSS`) e o alerta `SUSPICIOUS_TEXT_IN_CELL` dentro do Excel Desktop.

---

## 5. Riscos e Bloqueios Ativos

- `GOV-R01` (`main` sem Ruleset ativo), `LIC-R01` (release `v0.4.0` bloqueada por `RELEASE-GATES.md`), `SEC-R01` (bloqueia exposição em rede antes de autenticação OAuth 2.1 / Entra ID — Gate 3), `SCI-R01` (modelos verificados em conservação de massa e paridade code-to-code, mas **não validados com dados industriais reais de planta**), `SCI-R02` (correções de `SagMill v2` e capacidade/carregamento já integradas na `main`, aguardando parecer científico independente do ChatGPT nas Issues #56 e #59).
