---
status: active
updated_at: 2026-12-21T10:20:00-03:00
branch: chore/post-merge-sync-and-p1-validation
base_commit: 1c10efe8445485dbe2303182f14172a704113f8c
---

# Status do Projeto — CoreMiner-Sim (`PROJECT_STATUS.md`)

**Última atualização:** 2026-12-21 (`America/Sao_Paulo`)  
**Mantenedor:** Ricardo Olympio de Freitas | **Coordenador Dev:** Google Antigravity | **Implementação Core/Ciência:** OpenAI Codex | **Consultor:** ChatGPT | **Agente Corporativo M365:** Microsoft 365 Copilot | **Editorial:** Muse

> **Regra de rigor de governança:** CI verde (`success`) comprova exclusivamente build e testes automatizados — **não equivale a aprovação de Gate, não constitui homologação científica/corporativa e não autoriza publicação de release**.

---

## 1. Entregas Integradas na `main` (`1c10efe`) e Registro de Merges Antecipados

Em `2026-12-20`, o mantenedor Ricardo Olympio de Freitas (`@rolympio`) incorporou à `main` os 5 Pull Requests abaixo **antes** da emissão dos pareceres finais do consultor ChatGPT (recebidos em `2026-12-21T09:04Z` como **`AGUARDANDO EVIDÊNCIAS`**). Essa decisão de integração antecipada está registrada formalmente em `docs/governance/DECISION_LOG.md` (`DEC-20261220-MERGES-ANTECIPADOS`). **Não há aprovação retroativa de nenhum Gate.**

| PR | Branch Incorporada | Commit de Merge | Escopo Incorporado | CI pós-merge (técnico) | Status Real de Governança / Gate |
|---|---|---|---|---|---|
| [#55](https://github.com/rolympio/CoreMiner-Sim/pull/55) | `fix/sag-morrell-geometry` | `b785c0a` | Correção geométrica do comprimento dos cones na potência de Morrell (`SagMill v2`) | `success` | **AGUARDANDO EVIDÊNCIAS** (Issue #56 — `comment 7907036455`) |
| [#53](https://github.com/rolympio/CoreMiner-Sim/pull/53) | `feature/ai-skills-and-integrations` | `2b7c257` | CoreMiner AI Integration Fase 1: API Python, CLI `coreminer`, MCP Server (`100%` cobertura), importador, 16 Skills, 20 demos locais e currículo da Academia | `success` | **AGUARDANDO EVIDÊNCIAS** (Issue #54 — Gates 1 e 2, `comment 7907035677`) |
| [#57](https://github.com/rolympio/CoreMiner-Sim/pull/57) | `feature/excel-copilot-validation` | `c2d76c6` | Excel Office.js Add-in MVP (`manifest.xml`, proxy mesma origem endurecido HTTP + HTTPS TLS real) e manifestos M365 Copilot / Copilot Studio | `success` | **Nível 6 PENDENTE / Gate 3 BLOQUEADO** (sem validação Office.js no Excel Desktop nem tenant M365) |
| [#58](https://github.com/rolympio/CoreMiner-Sim/pull/58) | `science/parametros-capacidade` | `8c6c4a0` | Indicadores de capacidade e carregamento em peneiras e Knelson (`SCI-R02`, `capacity.py` `100%` cobertura) | `success` | **AGUARDANDO EVIDÊNCIAS** (Issue #59 — `comment 7907037109`) |
| [#51](https://github.com/rolympio/CoreMiner-Sim/pull/51) | `docs/fase0-imersao-cientifica` | `1c10efe` | Base de conhecimento (`docs/knowledge/`), Governança (`docs/governance/`), evidências da Fase Zero e `scripts/check_docs_consistency.py` | `success` | **AGUARDANDO EVIDÊNCIAS** (Issue #52 — Gate 0, `comment 7907034973`) |

> **Nota sobre histórico Git (IDs privados do Google Drive — Issue #52):** a remoção dos IDs privados em `HEAD` foi verificada por `scripts/check_docs_consistency.py` (`0` vazamentos nos arquivos atuais), porém **não elimina commits antigos do histórico Git**. Qualquer decisão de reescrita destrutiva de histórico ou auditoria/rotação de permissões no Drive compete exclusivamente ao mantenedor.

---

## 2. Verificação Pós-Merge na `main` (`1c10efe`) e Estado Objetivo de Clientes

| Verificação | Resultado Real Observado | Limite Explícito da Evidência |
|---|---|---|
| `uv run --no-sync pytest -m "not slow" -q` | **520 passed** (3 `slow` desmarcados), cobertura total **94%** (`mcp_server.py`: **100%**, `capacity.py`: **100%**, `solver/`: **100%**, `api.py`: **98%**) | Testes automatizados em ambiente local; não equivale a validação industrial nem a aprovação de Gate. |
| `uv run --no-sync python scripts/check_docs_consistency.py` | **`all_passed: true`** (55 equipamentos reconciliados 1:1, 64 referências válidas, média `39,0/12 = 3,25`, **67 arquivos escaneados** com **0** vazamentos em `HEAD` — ver `docs/audit/fase0/docs_consistency_report.json`) | Escaneia `HEAD`; não apaga histórico Git anterior. |
| `uv run --no-sync python integrations/verify_mcp_connection.py` | **`all_passed: true`** (MCP `2025-03-26`, 13 tools `stdio` e `POST /mcp`, circuito exemplo `12` iter, `P80 = 106,671556 µm`, `stdio_vs_http_abs_diff_um = 0.0`) | Valida cliente Python de referência; não substitui testes negativos extras do Gate 1 nem chamada por LLM. |
| **Claude Code `2.1.332` (P1)** | **Conexão MCP `stdio` verificada** (`claude mcp add-json --scope local coreminer ...` + `claude mcp list` → `coreminer: uv ... coreminer mcp - √ Connected`, `COREMINER_DISABLE_USER_MODELS=1`) | **Comprova apenas handshake/conexão MCP local** — não prova invocação autônoma de ferramenta por LLM nem isolamento de rede. |
| **OpenCode `1.19.6` (P2)** | **Conexão MCP `stdio` verificada** (`opencode mcp list --pure` usando schema de `integrations/opencode/opencode.json` → `✓ coreminer connected`, `COREMINER_DISABLE_USER_MODELS=1`) | **Comprova apenas conexão MCP local** — não prova execução de ferramenta por LLM nem isolamento *air-gap* completo do host. |
| **Excel Desktop `ProPlus2024Volume` (P0)** | Certificado `localhost.pem` confiado no Windows (`Invoke-WebRequest` HTTPS `200 OK`), catálogo SMB somente-leitura ativo e log `uvicorn` com `200 OK` nas 5 rotas | **Nível 6 permanece `PENDENTE`:** HTTP/HTTPS `200` não prova execução Office.js dentro do Excel Desktop. |
| **Ollama `0.40.16` (P2)** | Instalado, daemon parado e sem modelos baixados | Execução com LLM local não testada. |
| **Coordenação Editorial (Muse)** | Relatório semanal `MSG-20261220-001` lido em modo somente-leitura; `MUSE_HANDOFF_FASE1_VALIDADA.md` preparado como **roteirização técnica experimental** | Não autoriza divulgação pública como release oficial nem substitui Gate 7. |

---

## 3. Solicitações e Pareceres do Consultor ChatGPT (Todos em `AGUARDANDO EVIDÊNCIAS`)

| ID | Issue / PR | Commit Analisado | Último Parecer ChatGPT | Pendências Principais para Encerramento |
|---|---|---|---|---|
| `COREMINER-COPILOT365-002` | Issue [#50](https://github.com/rolympio/CoreMiner-Sim/issues/50) | `eafa88d` | Respondido por Antigravity (`7886672351`) | Validação corporativa em tenant M365 real (Gate 3) |
| `CONS-2026-12-20-001` | Issue [#52](https://github.com/rolympio/CoreMiner-Sim/issues/52) / PR #51 | `7152366` | **`AGUARDANDO EVIDÊNCIAS`** (`7907034973`, `2026-12-21T09:04Z`) | Decisão explícita do mantenedor sobre merge antecipado (registrada em `DEC-20261220-MERGES-ANTECIPADOS`), conferência de artefatos/histórico de IDs privados e reconciliação de Gates |
| `CONS-2026-12-20-002` | Issue [#54](https://github.com/rolympio/CoreMiner-Sim/issues/54) / PR #53 | `0ad91a7` | **`AGUARDANDO EVIDÊNCIAS`** (`7907035677`, `2026-12-21T09:04Z`) | Gate 1: testes negativos de schemas/negociação/notificações/limites/segurança; Gate 2: separar 20 demos locais de chamadas reais por agentes, evidenciar confirmação de hipóteses e equivalência GUI |
| `CONS-2026-12-20-003` | Issue [#56](https://github.com/rolympio/CoreMiner-Sim/issues/56) / PR #55 | `d8c7841` | **`AGUARDANDO EVIDÊNCIAS`** (`7907036455`, `2026-12-21T09:04Z`) | Cálculo independente (oráculo) das equações originais 13/15/20 de Morrell, unidades, domínio `Lc >= L`, referência publicada e migração de projetos |
| `CONS-2026-12-20-004` | Issue [#59](https://github.com/rolympio/CoreMiner-Sim/issues/59) / PR #58 | `f45c92c` | **`AGUARDANDO EVIDÊNCIAS`** (`7907037109`, `2026-12-21T09:04Z`) | Evidência de migração v1, valores não finitos, fronteira `100%`, exclusão explícita da água de fluidização e rastreabilidade de capacidade nominal |
| `REVIEW-PR60` | PR [#60](https://github.com/rolympio/CoreMiner-Sim/pull/60) | `9716799` | **`AGUARDANDO EVIDÊNCIAS`** (`7907037982`, `2026-12-21T09:04Z`) | 5 ajustes de precisão documental (MCP conexão vs LLM/air-gap, remover 30B/64K como mínimo demonstrado, Excel Nível 6 `PENDENTE`, Muse apenas roteirização experimental, registro de merges antecipados + reconciliação `67` arquivos) |

---

## 4. Decisões Pendentes do Mantenedor (`Ricardo`)

1. **Ativação do Ruleset na branch `main` (`GOV-R01`):** revisar e ativar `docs/governance/MAIN_BRANCH_RULESET_PROPOSAL.md`.
2. **Histórico Git de IDs privados do Drive:** decidir se mantém apenas a remoção em `HEAD` + revisão de permissões no Drive ou se autoriza procedimento formal de limpeza/rotação.
3. **Fechamento da trilha de licenciamento (`LIC-R01`):** `docs/licensing/RELEASE-GATES.md`, candidata `v0.4.0` e parecer jurídico da Licença Comercial + CLA (nenhuma release autorizada).
4. **Pastas Drive `09`/`10`/`11` (Copilot 365) e uso do handoff experimental do Muse:** somente após sua autorização explícita.

---

## 5. Riscos e Bloqueios Ativos

- `GOV-R01` (`main` sem Ruleset ativo), `LIC-R01` (release `v0.4.0` bloqueada por `RELEASE-GATES.md`), `SEC-R01` (bloqueia exposição em rede antes de autenticação OAuth 2.1 / Entra ID — Gate 3), `SCI-R01` (modelos **não validados com dados industriais reais de planta**), `SCI-R02` (`SagMill v2` e indicadores de capacidade/carregamento incorporados na `main`, porém **ainda em `AGUARDANDO EVIDÊNCIAS`** nas Issues #56 e #59).
