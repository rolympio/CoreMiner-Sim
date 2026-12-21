---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
package_version: 0.3.0
---

# Diagnóstico de Maturidade e Prontidão para Integração com IA

**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** Auditoria do comitê multidisciplinar (12 especialidades), execução real da suíte de testes e simulações, documentação oficial 2025–2026 de Microsoft Learn, GitHub, Anthropic, OpenAI, Google e MCP (`modelcontextprotocol.io`, `agentskills.io`).

---

## 1. Diagnóstico de Maturidade (Escala 0 a 5)

**Critérios da escala:**
- **0:** Inexistente.
- **1:** Protótipo / ad-hoc, sem padronização ou verificação.
- **2:** Inicial / funcional em cenário restrito, lacunas graves impedem uso amplo.
- **3:** Intermediário / sólido em escopo definido, mas com lacunas relevantes para produção corporativa ou científica.
- **4:** Maduro / bem estruturado, verificável, testado e pronto para extensão controlada.
- **5:** Referência industrial / validado em planta, certificado, governado e escalável em produção corporativa.

| # | Dimensão | Nota (0–5) | Justificativa Baseada em Evidências |
|---|---|---:|---|
| 1 | **Maturidade científica** | **2,5 / 5** | 55 equipamentos cobrindo cominuição, classificação, gravítico, flotação, magnético, desaguamento e pelotamento; verificação *code-to-code* King Ex. 10.1–10.5. Penalizado por: **zero validação com dados industriais reais**, ausência de liberação mineral 3D, química reativa, reologia, reconciliação de dados e 4 modelos experimentais + bugs pontuais (`SagMill` L468). |
| 2 | **Maturidade matemática** | **3,5 / 5** | Equações limpas, imutabilidade rigorosa (`SizeGrid`/`Stream`), balanço de massa fechado (`< 1e-9`–`1e-14 t/h`), transparência exemplar de proveniência (`docs/models/`, origens A–E). Penalizado por divergências em `PlittCyclone` ($R_w \approx R_v$), `KlimpelFlotation` (CSTR 1ª ordem), `KingFlotation` (sem arraste) e parâmetros inertes. |
| 3 | **Maturidade computacional** | **3,5 / 5** | Solver sequencial modular funcional (`solve_circuit` + Wegstein salvaguardado sem `clip(0)`), CCDS com 5 métodos de busca e memória auditável, simulação em milissegundos (2–23 ms). Penalizado por DFS dependente de ordem, Wegstein 1D (sem Broyden/Anderson), inicialização fixa em zero, execução síncrona sem cancelamento e GP $O(n^3)$ lento (~230 s). |
| 4 | **Modularidade** | **4,5 / 5** | Núcleo 100% livre de FastAPI/UI (confirmado no código), 55 equipamentos carregados pelo mesmo contrato de *entry points* `coreminer.equipment`, esquemas Pydantic rígidos (`extra="forbid"`). Pequenas ressalvas: `pyproject.toml` mistura dependências web nas obrigatórias e `__init__.py` vazio. |
| 5 | **Testabilidade** | **4,5 / 5** | 425 testes Python (95% cobertura; 100% no solver/API/project/stream/sizing), `mypy --strict` (0 erros em 85 arquivos), `ruff` + Bandit `S` limpo, 47 testes Vitest + `eslint --max-warnings 0`, `smoke_exe.py` no Windows. Faltam testes *nightly* para `@pytest.mark.slow`, segurança de I/O e E2E Playwright do app. |
| 6 | **Reprodutibilidade** | **4,0 / 5** | `uv.lock`, `golden_examples.json`, `calc_memory` com `request` completa + git SHA + versão + seed, exportação `.xlsx` com versão e SHA-256 dos modelos. Penalizado por não gravar seed/ambiente em `SimulationResult` padrão e por `bayesian`/estocásticos dependerem de orçamento fixo. |
| 7 | **Qualidade dos dados (I/O e Planilhas)** | **3,0 / 5** | Excel/CSV exportador excelente (5 abas + rastreabilidade + formula-injection guard); Planilha-modelo (`template.py`) e assistente *Minha planilha* (`mapping.py` + `ImportPreview`). Penalizado por: apenas `.xlsx`, 1 feed por vez, sem % passante/retido acumulado, sem re-malha em Python, bug `MappingDialog` >26 colunas, e falta de `max_row` + `data_type="s"` em `template.py`. |
| 8 | **Capacidade de integração** | **3,0 / 5** | OpenAPI 3.1 + JSON Schema autodescritivo de 55 equipamentos + fachada Python limpa (`simulate`, `calibrate_cyclone`, `design_grinding`, `inspect_sheet`, `read_mapped`). Penalizado por: **CLI inexistente**, **MCP Server inexistente**, API sem sessão/streaming/jobs assíncronos, e sem conectores M365/Excel. |
| 9 | **Segurança** | **2,0 / 5** | Adequada para uso **local mono-usuário** (`127.0.0.1`, `TrustedHostMiddleware`, 2 MB cap, `ruff S`, `pip-audit`). **Inadequada para uso corporativo em rede:** sem auth/Entra ID/RBAC, `user_models.py` executa `exec()` sem sandbox, `template.py` vulnerável a formula injection, `mapping.py`/`template.py` sem proteção contra zip-bomb, sem Code Signing no `.exe`. |
| 10 | **Documentação** | **3,5 / 5** | `docs/models/`, `docs/CCDS_*.md` e `central-de-ajuda/` (14 aulas, 51 vídeos PT/EN/ES) são excelentes. Penalizado por **drift severo** em `ARCHITECTURE.md` (raiz), `README.md`, `CLAUDE.md` e `docs/importacao-excel.md`, ausência anterior de `docs/knowledge/` e falta de manual do CCDS e da API. |
| 11 | **Distribuição** | **3,0 / 5** | Instalador Windows offline (`CoreMinerSim-Setup-0.3.0.exe`, sem admin) + GitHub Releases automatizadas + Central de Ajuda em GitHub Pages. Penalizado por ausência de assinatura digital (SmartScreen/EDR), ausência de pacote PyPI/Docker corporativo e ausência de distribuição via M365 Integrated Apps. |
| 12 | **Adequação corporativa** | **2,0 / 5** | Excelente transparência científica e alinhamento de engenharia, mas bloqueada hoje para adoção enterprise por: (a) transição de licença **AGPL-3.0-only** ainda bloqueada em `RELEASE-GATES.md` sem contrato comercial/CLA revisado, (b) falta de Code Signing, (c) falta de auth/Entra ID/auditoria SIEM/ZDR, (d) ausência de validação industrial. |

**Média aritmética simples (12 dimensões, 39,0 / 12):** **3,25 / 5** — **Núcleo arquitetural e testabilidade excelentes (4,5/5) para iniciar a camada de integração (CLI + Python API + MCP + Demo), mas segurança corporativa (2,0/5) e governança de licenciamento/adequação enterprise (2,0/5) são pré-requisitos bloqueantes antes de qualquer deploy corporativo ou Microsoft 365 Copilot em produção.**

---

## 2. Matriz de Compatibilidade com Plataformas de IA (Documentação Oficial 2026)

| Plataforma | MCP | Agent Skills (`SKILL.md`) | OpenAPI / Plugins | Auth Corporativa | Distribuição Enterprise | Offline / Air-Gapped |
|---|---|---|---|---|---|---|
| **Microsoft 365 Copilot (Declarative Agents)** | **Sim — somente `Streamable HTTP` (HTTPS remoto).** `stdio` não suportado. | Parcial (`agentskills.io`, ≤20k chars, máx. 8 skills), mas **scripts não viram tools** e sandbox não tem rede/`pip`. | **Sim (GA)** — API Plugin (`ai-plugin.json` v2.4+ + OpenAPI 3.x) | Entra ID SSO (OBO), OAuth 2.0 PKCE, `OAuthPluginVault` | M365 Admin Center → Integrated Apps (`.zip`) | Não |
| **Microsoft Copilot Studio** | **Sim — `Streamable HTTP`** (nativo ou Custom Connector) | Sim (procedural); ações exigem Connectors/MCP/Flows | **Sim (GA)** — Custom Connectors (OpenAPI) + Power Automate | Entra ID, OAuth 2.0, API Key + **Power Platform DLP** | Channels (Teams, M365 Copilot) + Admin Center | Não (on-prem só via On-Prem Data Gateway Premium) |
| **Microsoft Excel** | Indireto (via API no Add-in) | *Copilot skills for Excel* (`Office.js`) em **Preview — NÃO usar em produção** | **Task Pane Add-in (`Office.js`)** (GA). *Python in Excel* bloqueia rede; *Office Scripts* `fetch()` falha no Power Automate. | Entra ID SSO via **NAA + MSAL.js** | M365 Admin Center → Integrated Apps | Parcial (Excel Desktop + API em intranet local) |
| **GitHub Copilot** | **Sim** (`stdio` + `Streamable HTTP`) | **Sim** (`SKILL.md`, `.github/copilot-instructions.md`, `*.agent.md`) | Via MCP | GitHub Enterprise SSO + OAuth MCP | Políticas de Org/Repo Enterprise | Não (inferência cloud; MCP local ok) |
| **Anthropic Claude** | **Sim** (`stdio` + `Streamable HTTP` + Skills over MCP) | **Sim (nativo)** — `.claude/skills/`, UI, API | Via MCP / Tool Use | OAuth 2.1, SAML SSO, SCIM, ZDR | Claude for Teams / Enterprise (opt-in admin) | Parcial (MCP local; inferência cloud/Bedrock/Vertex) |
| **OpenAI ChatGPT & Codex** | **Sim** (`Streamable HTTP`/SSE em ChatGPT/Apps SDK; `stdio` no Codex) | **Sim (Codex / API)** — `SKILL.md` + `AGENTS.md` | Legado GPT Actions migrando para MCP + Apps SDK | OAuth 2.1, SAML SSO, RBAC, Secure MCP Tunnel | ChatGPT Team / Enterprise | Não (salvo provedor custom no Codex) |
| **Google Gemini / Antigravity / Vertex AI** | **Sim** (`stdio` + `Streamable HTTP`) | **Sim (nativo)** — `.agents/skills/`, `GEMINI.md` | **Sim** (Vertex AI Agent Builder / ADK OpenAPI + MCP) | Google Cloud IAM, OAuth 2.0, VPC-SC | Vertex AI Agent Engine / Gemini Enterprise | Não (inferência cloud; MCP local ok) |
| **OpenCode & Modelos Locais (Ollama / vLLM / LM Studio / Cline)** | **Sim** (`stdio` + HTTP local) | **Sim (OpenCode nativo)** — `SKILL.md` + `AGENTS.md` | Via MCP local | Local/Intranet (Bearer/TLS no vLLM) | Git interno / Docker / VM on-prem | **SIM — 100% Air-Gapped** (zero egresso; requer ≥30B + 32–64K ctx + grammar JSON) |

---

## 3. Portabilidade de Skills e Adaptadores Necessários

**Fato crítico comprovado:** uma skill `SKILL.md` criada para Antigravity, Claude Code ou Codex **NÃO executa o CoreMiner-Sim diretamente no Microsoft 365 Copilot**, porque:
1. Arquivos em `scripts/` não se registram como ferramentas executáveis no M365 Copilot;
2. O `CodeInterpreter` do M365 Copilot não possui acesso à rede nem permite `pip install coreminer`;
3. O M365 Copilot não suporta MCP via `stdio` (exige `Streamable HTTP` sobre HTTPS com OAuth/Entra ID);
4. O empacotamento corporativo exige manifesto M365 (`manifest.json`, `declarativeAgent.json`, `ai-plugin.json`) + App Registration no Entra ID + Integrated Apps.

**Padrão arquitetural obrigatório (*Core-First / Single Source of Truth*):**
1. **Camada 0 — Núcleo Python Oficial (`coreminer`)**: único solver e validação Pydantic.
2. **Camada 1A — API REST Corporativa (FastAPI + OpenAPI 3.1 + Entra ID + fila assíncrona + `user_models` desabilitado)**: alimenta **Declarative Agent API Plugin**, **Excel Task Pane Add-in (`Office.js` + NAA)** e **Power Platform Custom Connector**.
3. **Camada 1B — MCP Server Dual-Transport (`coreminer-mcp`)**:
   - `stdio` local → Antigravity, Claude Desktop/Code, Codex CLI, GitHub Copilot local, OpenCode/Cline (*Air-Gapped*).
   - `Streamable HTTP` + OAuth 2.1 / Entra ID → M365 Copilot, Copilot Studio, Claude.ai Enterprise, ChatGPT Enterprise, Vertex AI.
4. **Camada 2 — `SKILL.md` Portátil (`agentskills.io`, < 20.000 chars)**: contém apenas procedimentos, invariantes metalúrgicos e orquestração das tools (sem lógica pesada em scripts locais), reaproveitável em todas as plataformas compatíveis.

---

## 4. Caminho Mais Seguro para Microsoft 365 Copilot (Requisitos, Licenças e Custos)

| Fase | Mecanismo | Licenciamento / Custos / Infraestrutura | Quando Usar |
|---|---|---|---|
| **Fase 1 (Recomendada — MVP)** | **Declarative Agent + API Plugin (OpenAPI) / MCP Streamable HTTP** no M365 Copilot | Exige licença **M365 Copilot (\$30/usuário/mês)**; **não** dispara Power Platform Premium; sem cobrança extra de Copilot Credits; exige **Azure Container Apps** (HTTPS + Entra ID OBO) + deploy via **M365 Admin Center → Integrated Apps**. | Usuários corporativos já licenciados em M365 Copilot no Teams/Chat/SharePoint. |
| **Fase 2 (Engenharia Excel)** | **Excel Task Pane Add-in (`Office.js` + Entra ID NAA/MSAL.js)** sobre a mesma API REST | **Não** exige M365 Copilot (\$30/mês) nem Copilot Studio (funciona com M365 padrão); deploy via Integrated Apps; custo apenas do hosting Azure/intranet. | Leitura/escrita determinística de tabelas granulométricas e balanços direto no Excel (contorna bloqueio de rede do Python in Excel). |
| **Fase 3 (Opcional sob demanda)** | **Copilot Studio + MCP / Custom Connector + Power Automate** | Atende usuários **sem** M365 Copilot via **Copilot Credits PAYG (~\$0,01/crédito: 5 cr/ação, 10 cr/Graph)**; **aciona Power Platform Premium** para Custom Connectors e **On-Premises Data Gateway**; governado por **Power Platform DLP**. | Quando houver gravação automática em SharePoint/Dataverse, usuários sem licença M365 Copilot ou exigência de backend estritamente on-prem via Gateway. |
| **Trilha Paralela Confidencial** | **CoreMiner MCP `stdio` + OpenCode/Cline + Ollama/vLLM local** | Zero custo de nuvem/licença externa; requer GPU local/servidor interno (≥24 GB VRAM, modelo ≥30B). | Dados minerais restritos / políticas *air-gapped* com zero egresso. |
