# Avaliação Técnica de Conhecimento dos Agentes & Auditoria Independente (Especialidade 12)

**Commit base auditado:** `6469e7500d944b3b1507787ca72f975587e79532`  
**Commit final da Fase Zero (`docs/fase0-imersao-cientifica`):** `37133f8` (35 arquivos criados, 0 arquivos de produção modificados)  
**Data:** 2026-12-20

---

## 1. Metodologia da Prova e da Auditoria

1. **Agente Candidato (sem contexto prévio desta conversa):** recebeu acesso exclusivo ao repositório `d:/Projetos/CoreMiner-Sim` (usando [AGENTS.md](../../../AGENTS.md), [SKILL.md](../../../.agents/skills/coreminer-project-expert/SKILL.md), a base [docs/knowledge/](../../../docs/knowledge/COREMINER_OVERVIEW.md) e o código-fonte) e respondeu às **15 perguntas obrigatórias** da Seção 15 com citações de código, documentação e evidências de execução.
2. **Auditor Independente (Especialidade 12):** outro agente isolado conferiu cada resposta diretamente contra o código-fonte em `src/coreminer/` e `pyproject.toml`, atribuiu notas de `0` a `10` e auditou todos os 35 arquivos entregues na Fase Zero.

---

## 2. Resultado da Avaliação Técnica (15 Perguntas)

| # | Pergunta Avaliada | Nota (0–10) | Veredito da Conferência no Código |
|---|---|---:|---|
| 1 | Como o solver funciona? | **10,0** | Arquitetura funcional (`solve_circuit`, `solve_fixed_point`, `simulate`), `_validate`, DFS, `TopologicalSorter`, `UnitError` e pós-processamento 100% verificados. |
| 2 | Como os reciclos são tratados? | **9,5** | `_tears` DFS, `np.zeros`, Wegstein 1D salvaguardado sem `clip(0)` corretos. *Ressalva (-0,5):* `atol=1e-11`/`rtol=1e-9` são os defaults passados por `solve_circuit` (`circuit.py:117-118`), enquanto `solve_fixed_point` (`fixed_point.py:28-29`) tem defaults `1e-9` e `0.0`. |
| 3 | Quais modelos estão implementados? | **9,5** | Exatamente 55 *entry points* (`pyproject.toml:20-74`: 24 originais + 31 King), 40 implementados + 11 parciais + 4 experimentais. *Ressalva (-0,5):* `class UserModel` inicia em `user_models.py:84` (citado `85`). |
| 4 | Quais equações são utilizadas? | **10,0** | Equações de `SizeGrid`/`Stream`, Wegstein, Whiten, Cone CSS, Nordberg, HPGR, PBM/HF/Austin 3-CSTR (`0.0137, 0.2123, 0.7740` em `comminution.py:248-251`), Rod/SAG/Vertical, Plitt SysCAD vs `CYCL`, peneiras, gravítico, flotação/magnética, Ng/Kynch, pelotamento, `least_squares`, Bond e Austin (1990 Eq. 6) confirmadas. |
| 5 | Quais são os limites de cada modelo? | **10,0** | Limites estruturais, ausência de validação industrial e todos os defeitos específicos (`SagMill:468`, `AustinBallMill:243`, parâmetros inertes, `KlimpelFlotation`, `KingFlotation`, `PlittCyclone`, `VacuumFilter`, CCDS HF origem D) confirmados no código. |
| 6 | Como criar um projeto programaticamente? | **9,5** | `load_equipment_types()`, `model_json_schema()`, `Project` Pydantic e [programmatic_simulation.py](../../../.agents/skills/coreminer-project-expert/examples/programmatic_simulation.py) verificados. *Omissão menor (-0,5):* não detalhou `len(apertures_um) >= 2` e marcação de `example_units`. |
| 7 | Como executar uma simulação? | **10,0** | Confirmado que não há CLI; pontos exatos `simulate` (`project.py:238`), `solve` (`project.py:184`), `solve_circuit` (`circuit.py:112`) e `POST /api/simulate` (`api.py:153-155`). |
| 8 | Como verificar a conservação de massa? | **10,0** | `_residual`, `unit_residuals`, `global_residual`, bloqueio *fail-fast* via `UnitError` (`circuit.py:36-65, 187-205`) e evidências reais (`0.0` a `2.21e-09 t/h`). |
| 9 | Como identificar falhas de convergência? | **10,0** | `ConvergenceError` (`fixed_point.py:12,66-68`), laços fechados (`circuit.py:176-182`), HTTP 400 (`api.py:85-90`), `_inert` (`project.py:209-235`), caso 7 real (`1000` iter / `60 t/h`) e `RuntimeError → 500` em `calibration.py:78`. |
| 10 | Como reproduzir resultados? | **10,0** | `uv.lock`, `format_version=1`, `model_version`/`model_sha256`, ordem determinística, `calc_memory` (`design/memory.py:92-150`), `golden_examples.json`, `test_ch10_benchmarks.py`. |
| 11 | Como integrar uma API sem duplicar o solver? | **10,0** | Núcleo livre de FastAPI verificado; camada fina sobre fachadas oficiais, paridade OpenAPI e controles corporativos externos ao solver. |
| 12 | Como conectar um agente de IA? | **10,0** | 3 camadas: núcleo Python, MCP Dual-Transport (`stdio` + `Streamable HTTP`) + REST OpenAPI 3.1, e `SKILL.md` portátil (`<20k` chars) com `SheetView` e *Human-in-the-Loop*. |
| 13 | Como proteger dados industriais? | **10,0** | Kill-switch `user_models.py`, fixes (`template.py:157-192`, `mapping.py:63`, `template.py:225`, `spreadsheet.py:212`, `coreminer.spec`), Entra ID OBO + RBAC, ZDR ou air-gapped, defesa contra prompt injection e SIEM sem payloads sensíveis. |
| 14 | Quais funcionalidades ainda não existem? | **10,0** | Inventário fiel sem falsos positivos/negativos (validação industrial, liberação 3D, química reativa, térmico/gás/queima, reologia, reconciliação BILCO, dinâmica/OPC UA, CLI, MCP, auth/jobs assíncronos, Code Signing, `RELEASE-GATES`). |
| 15 | Qual é o caminho mais seguro para integrar Microsoft 365 Copilot? | **10,0** | Restrições técnicas de M365 Copilot/Excel corretas, pré-requisitos claros e roteiro faseado (Declarative Agent OpenAPI/MCP HTTP → Excel Task Pane Add-in NAA → Copilot Studio opcional + trilha air-gapped). |

> [!TIP]
> **Resultado Oficial do Teste de Conhecimento:** **APROVADO** — Média **9,90 / 10** (`148,5 / 150`), comprovando que a nova base `docs/knowledge/` e a skill `coreminer-project-expert` capacitam um agente recém-iniciado a operar com precisão cirúrgica sobre o CoreMiner-Sim.

---

## 3. Achados da Auditoria Independente sobre os Entregáveis — Todos Corrigidos

A Especialidade 12 identificou **5 inconsistências pontuais** nos arquivos recém-criados em `docs/knowledge/`, todas **corrigidas antes do commit `37133f8`**:

| Severidade | Arquivo | Achado da Auditoria Independente | Resolução Aplicada |
|---|---|---|---|
| **Alta** | [UNITS_AND_CONVENTIONS.md](../../../docs/knowledge/UNITS_AND_CONVENTIONS.md#L32) | Citava campo magnético em `T` (`_t`) em `JonesWhims`, mas `JonesWhimsParams` usa `stratification_alpha` (`m³/kg`) e `susceptibility_by_species` (`-`). | Corrigido explicitando `m³/kg` e que campo em Tesla não é modelado. |
| **Alta** | [EQUIPMENT_CATALOG.md](../../../docs/knowledge/EQUIPMENT_CATALOG.md#L20) | Listava entradas do `core.mixer` como `first..sixth`, mas `basic.py:12` define `("first", "second", "input_3", "input_4", "input_5", "input_6")`. | Corrigido para `` `first`, `second`, `input_3..input_6` ``. |
| **Alta** | [SCIENTIFIC_MODELS.md](../../../docs/knowledge/SCIENTIFIC_MODELS.md#L65-L68) | Erro de digitação `"10 equipamentos"` antes de listar 11 parciais. | Corrigido para **40 implementados + 11 parciais + 4 experimentais = 55**. |
| **Baixa** | [EQUIPMENT_CATALOG.md](../../../docs/knowledge/EQUIPMENT_CATALOG.md#L120) | Off-by-one: `user_models.py:85` → `class UserModel` começa na linha `84`. | Corrigido para `user_models.py:84`. |
| **Baixa** | [AI_INTEGRATION_READINESS.md](../../../docs/knowledge/AI_INTEGRATION_READINESS.md#L41) | Citava "média ponderada `3,2 / 5`" sem pesos; média aritmética real (`39,0 / 12`) é **`3,25 / 5`**. | Corrigido para média aritmética simples `3,25 / 5`. |

---

## 4. Parecer Final da Auditoria Independente

- **Integridade do código-fonte funcional:** verificada via `git diff --stat` (0 alterações em `src/`, `web/`, `tests/`, `LICENSE`, `pyproject.toml`, `README.md`, `ARCHITECTURE.md` ou `.claude/`).
- **Verificações automatizadas pós-criação das skills:** `ruff check` (`All checks passed!`) e `ruff format --check` (`162 files already formatted`).
- **Veredito Final:** **FASE ZERO APROVADA E LIBERADA** para apresentação ao mantenedor e solicitação de aprovação do [plano_implementacao_ai_integration.md](./plano_implementacao_ai_integration.md).
