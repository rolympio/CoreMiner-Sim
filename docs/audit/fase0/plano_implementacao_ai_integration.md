# Plano de Implementação — CoreMiner AI Integration

**Mantenedor:** Ricardo Olympio de Freitas  
**Commit base auditado:** `6469e7500d944b3b1507787ca72f975587e79532` (versão `0.3.0`, branch de documentação `docs/fase0-imersao-cientifica`)  
**Data:** 2026-12-20  
**Pré-requisito:** Aprovação explícita do mantenedor antes de alterar qualquer código de produção ou abrir PRs de implementação.

> [!IMPORTANT]
> **Princípio arquitetural inegociável (*Core-First / Single Source of Truth*):** todas as novas interfaces (API Python pública, CLI, REST Corporativa, MCP Server, Declarative Agent M365 Copilot, Excel Add-in e agentes locais) consomem exclusivamente o **solver oficial** (`coreminer.project.simulate`, `solve`, `calibrate_cyclone`, `design_grinding`, `inspect_sheet`, `read_mapped`, `to_xlsx`). **Nenhum segundo solver será criado.**

---

## 1. Arquitetura-Alvo da Iniciativa CoreMiner AI Integration

```mermaid
flowchart TB
  subgraph USERS["Canais de Usuário e Agentes de IA"]
    M365["Microsoft 365 Copilot (Declarative Agent)"]
    EXCEL["Microsoft Excel (Task Pane Add-in Office.js + NAA)"]
    STUDIO["Copilot Studio + Power Automate (Opcional Fase 3)"]
    DEVAI["Antigravity / Claude / ChatGPT / GitHub Copilot"]
    AIRGAP["OpenCode / Cline + Ollama/vLLM (100% Air-Gapped)"]
    CLI_U["Engenheiros / CI / Scripts (CLI + Python SDK)"]
  end

  subgraph ADAPTERS["Camada de Adaptadores e Governança"]
    MCP_HTTP["MCP Server — Streamable HTTP (HTTPS + Entra ID OAuth 2.1)"]
    MCP_STDIO["MCP Server — stdio (Local, Zero Rede)"]
    REST_ENT["REST API Corporativa (FastAPI + Entra ID OBO + Fila Assíncrona + SIEM)"]
    CLI["coreminer CLI (simulate, validate, design, calibrate, import, export, bench, mcp)"]
    SDK["coreminer Public Python API (__init__.py)"]
  end

  subgraph CORE["Núcleo Oficial Preservado (src/coreminer/)"]
    SOLVER["project.simulate / solver.solve_circuit (Wegstein)"]
    EQUIP["55 Equipamentos Nativos (coreminer.equipment)"]
    CAL["calibration.py + design/ (CCDS)"]
    DATA["mapping.py v2 + template.py + spreadsheet.py"]
  end

  M365 -- "API Plugin OpenAPI / MCP HTTP" --> REST_ENT
  M365 -. "MCP Streamable HTTP" .-> MCP_HTTP
  EXCEL -- "HTTPS + Entra NAA" --> REST_ENT
  STUDIO -- "Custom Connector / MCP" --> MCP_HTTP
  DEVAI -- "MCP HTTP / stdio" --> MCP_HTTP
  DEVAI --> MCP_STDIO
  AIRGAP -- "MCP stdio" --> MCP_STDIO
  CLI_U --> CLI
  CLI_U --> SDK

  MCP_HTTP --> SDK
  MCP_STDIO --> SDK
  REST_ENT --> SDK
  CLI --> SDK
  SDK --> SOLVER
  SDK --> EQUIP
  SDK --> CAL
  SDK --> DATA
```

---

## 2. Análise de Riscos e Mitigações (Entregável 13)

| ID | Risco | Prob. | Impacto | Mitigação Obrigatória |
|---|---|---|---|---|
| **R-01** | **Bloqueio jurídico/compliance por transição AGPL-3.0-only** (`RELEASE-GATES.md` em `BLOCKED FOR RELEASE`; `version=0.3.0` conflita com release MIT; mineradoras barram AGPL em servidores internos/M365) | Alta | Crítico | **Gate antes de qualquer oferta comercial/SaaS:** fechar `INTELLECTUAL-PROPERTY-CHECKLIST.md`, auditar 50 deps Python, elevar candidata para `v0.4.0` e obter parecer jurídico da **Licença Comercial + CLA** antes de comercializar API/MCP/M365 Copilot. |
| **R-02** | **RCE via `user_models.py` (`exec()`) e plugins** em servidor REST/MCP | Média | Crítico | Feature flag de bloqueio rígido (`COREMINER_ALLOW_USER_MODELS=false` por padrão em modo servidor/MCP); em nuvem multi-tenant, desabilitar fisicamente `user_models` e plugins dinâmicos. |
| **R-03** | **Formula Injection (`template.py`) e Zip-Bomb OOM (`mapping.py`/`template.py`)** via planilhas de clientes | Alta | Alto | Corrigir antes da Demo (Sprint 0): forçar `cell.data_type="s"` em `template.py`, impor `max_row`/`max_col` + `book.close()` + checagem de razão de descompressão, ampliar escape CSV (`\t`, `\r`, espaço inicial) e testar `DEFUSEDXML` no `.exe`. |
| **R-04** | **Indirect Prompt Injection via células de planilhas/nomes de projetos** | Alta | Alto | IA **nunca** executa código livre nem altera projeto diretamente: IA apenas propõe JSON `Mapping` / `Project` validado por Pydantic (`extra="forbid"`), com confirmação humana (*Human-in-the-Loop*) antes de simular/exportar. |
| **R-05** | **Vazamento de dados industriais confidenciais (teores, reservas, geometalurgia)** em LLMs públicos | Alta | Crítico | Modo **100% local/air-gapped** (Ollama/vLLM + MCP `stdio`) e modo nuvem exclusivamente via **ZDR** (Azure OpenAI / Microsoft Foundry no tenant do cliente), enviando apenas `SheetView` (amostra mínima) com consentimento explícito por envio e logs SIEM sem payloads sensíveis. |
| **R-06** | **Alucinação científica / falsa alegação de validação industrial** | Alta | Alto | Propagação obrigatória de `example_units`, `warnings`, origens `A–E`, status do Benchmark Runner (`tier-1`/`tier-2`/`tier-3`) e selo *"Não validado com dados industriais reais"* em todas as respostas MCP/REST/relatórios. |
| **R-07** | **DoS de CPU em `/api/design/grinding` síncrono** (~26–240 s por chamada) | Média | Alto | Introduzir fila de jobs assíncronos (`202 Accepted` + polling/cancelamento), timeout rígido por job e rate-limiting por usuário/tenant. |
| **R-08** | **Suposição falsa de portabilidade direta de `SKILL.md` para M365 Copilot** | Média | Médio | Separar rigorosamente **skills internas de dev** (`.agents/skills/`) de **adaptadores de usuário final** (Declarative Agent + OpenAPI/MCP Streamable HTTP + Excel Task Pane Add-in). |
| **R-09** | **Bugs científicos pontuais auditados** (`SagMill` `cone_morrell` L468, parâmetros inertes, bug `MappingDialog` >26 col.) | Certa | Médio | Corrigir no Sprint 0 com testes de regressão independentes e incremento de `version` onde houver alteração numérica. |
| **R-10** | **Bloqueio de SmartScreen / EDR Windows** por ausência de Code Signing | Certa | Médio | Contratar certificado EV/OV Code Signing (ou Azure Trusted Signing) no pipeline `release.yml` antes de rollout em estações corporativas. |

---

## 3. Primeira Demonstração Funcional Prioritária (Caminho Crítico)

**Fluxo ponta a ponta alvo (Marco M-DEMO):**

```mermaid
flowchart LR
  A["Planilha desorganizada (.xlsx/.csv de laboratório)"] --> B["inspect_sheet v2 (amostra segura SheetView)"]
  B --> C["Agente IA (Local Ollama ou Cloud ZDR) propõe Mapping + unidade + malha"]
  C --> D["Validação Determinística (Pydantic + read_mapped v2 + re-malha + erros Aba!C7)"]
  D --> E["Conferência Humana (ImportPreview antes→depois)"]
  E --> F["Execução Real do CoreMiner (project.simulate — Wegstein)"]
  F --> G["Relatório Reproduzível (.xlsx 5 abas + JSON memória + SHA-256 + avisos)"]
```

**O que já está pronto para reaproveitar (Fase Zero):** `inspect_sheet`, `read_mapped`, `parse_number`, `ImportPreview`, `ImportDialog`, `project.simulate`, `to_xlsx`, `to_csv`.  
**O que falta construir para fechar a Demo ponta a ponta:**
1. Estender `mapping.py` para `.csv`, `% passante acumulado` / `% retido acumulado`, leitura de coluna de aberturas + interpolação de malha (migrando `redistributeColumn` de `web/src/model.ts` para Python), e múltiplos targets (`feeds` + `measurements`).
2. Expor `coreminer` CLI + MCP Server `stdio` (com tools `inspect_spreadsheet`, `propose_and_validate_mapping`, `simulate_project`, `export_report`).
3. Conectar um agente (Antigravity / Claude / OpenCode local com Ollama) executando o fluxo real em uma planilha sintética desorganizada (sem dados confidenciais), gerando relatório `.xlsx` + JSON auditável verificável.

---

## 4. Plano Dedicado de Integração Microsoft 365 Copilot (Entregável 16)

Baseado na documentação oficial verificada (2026):

### 4.1 Estratégia Híbrida Faseada (Menor Risco e TCO)
1. **Fase M365-1 (MVP Corporativo — Declarative Agent + API Plugin OpenAPI & MCP Streamable HTTP):**
   - **Infraestrutura:** Backend único em **Azure Container Apps** (HTTPS/TLS 1.3, VNet integration, `COREMINER_ALLOW_USER_MODELS=false`, fila assíncrona para CCDS) expondo `/openapi.json` e `/mcp` (`Streamable HTTP`).
   - **Autenticação:** App Registration no **Microsoft Entra ID** com SSO **On-Behalf-Of (OBO)** / OAuth 2.0 + PKCE (`OAuthPluginVault`).
   - **Empacotamento:** `manifest.json` + `declarativeAgent.json` + `ai-plugin.json` (v2.4+) + skill procedural leve (`SKILL.md` < 20k chars, sem scripts locais).
   - **Distribuição:** **Microsoft 365 Admin Center → Integrated Apps** (upload `.zip`, escopo por grupos Entra ID, revogação centralizada).
   - **Licenciamento e Custos:** Requer licença **Microsoft 365 Copilot (\$30/usuário/mês)**; **não** aciona Power Platform Premium nem cobrança extra de Copilot Credits; custo operacional adicional restrito ao Azure Container Apps.
2. **Fase M365-2 (Engenharia Pesada no Excel — Excel Task Pane Add-in):**
   - **Por quê:** *Python in Excel* bloqueia rede externa; *Office Scripts* `fetch()` falha no Power Automate; *Copilot skills for Excel* está em **Preview** (não recomendado para produção).
   - **Implementação:** Add-in `Office.js` (Task Pane) autenticado via **Entra ID Nested App Authentication (NAA) + MSAL.js**, consumindo a **mesma API REST** da Fase M365-1 para ler intervalos selecionados, mapear granulometria, simular e gravar tabelas/gráficos direto nas abas do Excel.
   - **Licenciamento:** Funciona com qualquer licença **Microsoft 365 padrão** (não exige \$30/mês de M365 Copilot). Distribuído via **Integrated Apps**.
3. **Fase M365-3 (Opcional sob demanda — Copilot Studio + Power Platform):**
   - Ativar **apenas** quando o cliente exigir: (a) acesso para usuários **sem** licença M365 Copilot via **Copilot Credits PAYG (~\$0,01/crédito; 5 cr/ação, 10 cr/Graph)**; (b) gravação automática em SharePoint/Dataverse via **Power Automate**; ou (c) backend estritamente atrás de firewall via **On-Premises Data Gateway**.
   - **Requisitos obrigatórios:** licença **Power Platform Premium / Process** e configuração de políticas **Power Platform DLP** (classificando Custom Connectors / endpoints MCP em *Business* com restrição por padrão de URL).

---

## 5. Backlog Priorizado e Roadmap em Entregas Pequenas e Independentes (Entregáveis 14, 15 e 17)

| Fase | Entrega Independente | Escopo Técnico | Dependências | Critério de Pronto (DoD) |
|---|---|---|---|---|
| **E0 — Hardening & Fixes** | **E0.1** Correções de segurança de planilhas | `template.py` (`data_type="s"`), `max_row`/`max_col` + `book.close()` em `mapping.py`/`template.py`, CSV escape (`\t`, `\r`, espaço), `defusedxml` em `coreminer.spec` + `smoke_exe.py`, handler `RuntimeError` em `api.py` | Aprovação do mantenedor | Testes de segurança (zip-bomb, formula injection, XXE) + CI verde |
| **E0 — Hardening & Fixes** | **E0.2** Correções científicas e de UI auditadas | Fix `SagMill` `cone_morrell` (`comminution.py:468`), auditar/corrigir parâmetros inertes (`IdealScreen`, `Knelson`, `DewateringScreen`), fix `MappingDialog.tsx:19` (>26 col.), sync `api.py → openapi.json` no CI | Aprovação do mantenedor | Testes unitários + revisão científica + `version` bump onde aplicável |
| **E0 — Licenciamento** | **E0.3** Fechamento de `RELEASE-GATES.md` *(trilha do mantenedor)* | Auditoria das 50 deps Python, SBOM Windows, `v0.4.0` candidata, revisão jurídica da Licença Comercial + CLA | Decisão do mantenedor | `RELEASE-GATES.md` liberado antes de qualquer deploy corporativo |
| **E1 — Fundação SDK & CLI** | **E1.1** API Python pública (`src/coreminer/__init__.py`) + extras opcionais | Exportar façade estável (`Project`, `simulate`, `solve`, `calibrate_cyclone`, `design_grinding`, `inspect_sheet`, `read_mapped`, `to_xlsx`, `load_equipment_types`) + extras `[api]`, `[xlsx]`, `[mcp]` em `pyproject.toml` | E0.1 | `import coreminer` limpo sem importar FastAPI; testes de contrato |
| **E1 — Fundação SDK & CLI** | **E1.2** CLI oficial (`coreminer`) | `[project.scripts]` com subcomandos: `simulate`, `validate`, `equipment`, `calibrate`, `design`, `import-inspect`, `import-mapped`, `export`, `bench` (saída JSON/tabela, exit codes determinísticos) | E1.1 | Testes CLI + execução headless em CI |
| **E2 — Dados Inteligentes & DEMO** | **E2.1** Motor de Planilhas v2 (`mapping.py` + re-malha Python) | Suporte `.csv`, `% passante`/`retido acumulado`, re-malha granulométrica em Python, múltiplos feeds + `measurements`, tratamento de linhas vazias/subtotais | E0.1, E1.1 | Cobertura ≥95% em `mapping.py` com 10+ layouts sintéticos desorganizados |
| **E2 — Dados Inteligentes & DEMO** | **E2.2** MCP Server local (`stdio`) — `coreminer-mcp` | Tools tipadas (`list_equipment`, `get_equipment_schema`, `inspect_spreadsheet`, `validate_mapping`, `simulate_project`, `calibrate_plitt`, `design_grinding`, `export_report`), `user_models` bloqueado, propagação obrigatória de avisos/origens | E1.1, E2.1 | Testes de protocolo MCP + zero duplicação de solver |
| **E2 — Dados Inteligentes & DEMO** | **E2.3 — MARCO DEMO PONTA A PONTA** | **Planilha desorganizada → IA propõe `Mapping` → validação determinística → simulação real CoreMiner → relatório `.xlsx` + JSON reproduzível** (validado em Antigravity, Claude Code e OpenCode + Ollama offline) | E1.2, E2.1, E2.2 | Script + vídeo/log reproduzível com massa conservada e rastreabilidade SHA-256 |
| **E3 — Benchmark & Qualidade** | **E3.1** Benchmark Runner Científico (`coreminer bench`) | Suítes `tier-1-verification`, `tier-2-code-to-code` (King Cap. 10) e esqueleto `tier-3-industrial-holdout`; manifesto de status por `type_id`; CI *nightly* incluindo `@pytest.mark.slow` e testes de acurácia de agentes | E1.2 | Relatório JSON/MD versionado por commit + workflow `nightly.yml` |
| **E4 — REST Corporativa & MCP Remoto** | **E4.1** REST API Corporativa + Jobs Assíncronos | Fila assíncrona (`202 Accepted`, polling, cancelamento, timeout) para `/api/design/grinding`, sessões opcionais de projeto, rate-limiting, kill-switch `user_models`, logs SIEM sem payload sensível | E0.1, E1.1 | Testes de carga, cancelamento e segurança |
| **E4 — REST Corporativa & MCP Remoto** | **E4.2** MCP `Streamable HTTP` + Entra ID OAuth 2.1 / OBO | Mesmo MCP Server em modo HTTPS com validação JWT Entra ID, RBAC, isolamento por tenant e container Azure Container Apps | E0.3, E4.1 | Pentest básico + checklist `coreminer-security-review` aprovado |
| **E5 — Ecossistema Microsoft 365** | **E5.1** Declarative Agent para Microsoft 365 Copilot | Pacote M365 (`manifest.json`, `declarativeAgent.json`, `ai-plugin.json` OpenAPI/MCP), skill procedural `<20k` chars, guia Integrated Apps + Entra ID | E4.2 | Teste em tenant M365 de desenvolvimento |
| **E5 — Ecossistema Microsoft 365** | **E5.2** Excel Task Pane Add-in (`Office.js` + NAA) | Leitura de intervalo selecionado → mapeamento assistido → simulação via API → escrita determinística de resultados/PSD na planilha | E4.1, E4.2 | Teste em Excel Desktop Windows + Excel Web |
| **E5 — Ecossistema Microsoft 365** | **E5.3** Pacote Copilot Studio + Power Platform *(sob demanda)* | Custom Connector OpenAPI, template Power Automate (SharePoint) e guia Power Platform DLP + On-Premises Data Gateway | E4.2 | Validação em ambiente Power Platform sandbox |
| **E6 — Multi-Plataforma & Skills de Usuário** | **E6.1** Pacotes para Claude, ChatGPT, Gemini e Modelos Locais Air-Gapped | **Skills de usuário final** (separadas das skills internas de dev), receitas MCP para Claude Desktop/Enterprise, ChatGPT Apps/Connectors, Gemini/Antigravity e bundle air-gapped (OpenCode/Cline + Ollama/vLLM ≥30B, 64K ctx) | E2.2, E4.2 | Guia verificado por plataforma |
| **E7 — Documentação & AI Academy** | **E7.1** Reconciliação Documental e Anti-Drift em CI | Atualizar `README.md`, `ARCHITECTURE.md` (raiz), `docs/importacao-excel.md`, unificar tokens visuais (`brand/tokens.json`), adicionar testes CI `test_docs_models_coverage.py` e `test_metadata_consistency.py` | E1.2 | CI falha em qualquer drift entre código, catálogo e docs |
| **E7 — Documentação & AI Academy** | **E7.2** Videoaulas e **CoreMiner AI Academy** | Empacotar pipeline Playwright + Manim (`graficos_ai.py`) + Whisper + FFmpeg (removendo paths externos hardcoded), produzir módulos de CCDS, Importação Inteligente, MCP/Air-Gapped e M365 Copilot em PT/EN/ES | E2.3, E5.1, E7.1 | Aulas publicadas na Central de Ajuda (`/pt/`, `/en/`, `/es/`) e YouTube |

---

## 6. Decisões Solicitadas ao Mantenedor para Avançar

1. **Aprovar o plano acima** (ou ajustar prioridades das entregas E0–E7) para autorizar o início da execução do *PROMPT MASTER — COREMINER AI INTEGRATION*.
2. **Confirmar a prioridade de curto prazo:** iniciar por **E0.1/E0.2 (Hardening + Fixes) → E1 (SDK/CLI) → E2 (Planilhas v2 + MCP `stdio` + Demo ponta a ponta)** antes de provisionar infraestrutura Azure/Microsoft 365 (E4–E5).
3. **Orientar sobre a trilha de licenciamento (E0.3):** manter o desenvolvimento da camada AI Integration sob o regime atual até fechamento dos `RELEASE-GATES.md` e definição da versão `v0.4.0`.
