---
status: active
audit_date: 2026-12-20
reference_commit: 6469e7500d944b3b1507787ca72f975587e79532
local_main_commit: 53c003c5304933ae936ded46c7b9b8f98b3ed7dc
package_version: 0.3.0
---

# CoreMiner-Sim — Visão Geral da Base de Conhecimento

**Mantenedor:** Ricardo Olympio de Freitas  
**Repositório oficial:** https://github.com/rolympio/CoreMiner-Sim  
**Commit de referência:** `6469e7500d944b3b1507787ca72f975587e79532` (branch `docs/fase0-imersao-cientifica` a partir de `origin/main`; branch local `main` preservada em `53c003c`)  
**Data da auditoria:** 2026-12-20  
**Evidências utilizadas:** `pyproject.toml`, `README.md`, `LICENSE`, `LICENSING.md`, `docs/licensing/RELEASE-GATES.md`, `src/coreminer/**`, `web/**`, `tests/**`, execução real da suíte (`pytest`: 425 passed, 95% cobertura; `vitest`: 47 passed).

---

## 1. Propósito e Natureza do Software

O **CoreMiner-Sim** é um simulador científico de processos minerais em **regime permanente** (*steady-state*), composto por:

1. **Núcleo numérico puro em Python 3.12** (`src/coreminer/`): correntes imutáveis de polpa (`Stream`) parametrizadas por classes granulométricas (`SizeGrid`) e espécies minerais (`Species`), solver sequencial modular com aceleração de Wegstein (`coreminer.solver`), catálogo de **55 equipamentos nativos** (24 originais + 31 da biblioteca R. P. King / MODSIM) registrados via *entry points* `coreminer.equipment`, suporte a modelos `.py` definidos pelo usuário (`coreminer.user_models`), calibração de fatores Plitt (`coreminer.calibration`), importação/exportação Excel e CSV (`spreadsheet.py`, `template.py`, `mapping.py`) e **CoreMiner Circuit Design Studio — CCDS Etapa 1** (`coreminer.design`, projeto inverso de circuito de moagem fechado).
2. **API HTTP local em FastAPI** (`src/coreminer/api.py`): 16 rotas REST sem autenticação, restritas a `127.0.0.1`/`localhost` via `TrustedHostMiddleware`, com contrato OpenAPI 3.1 versionado (`web/openapi.json` → `web/src/api/schema.d.ts`).
3. **Interface gráfica web em React 19 + TypeScript + React Flow** (`web/`): editor visual de fluxogramas (*Process Simulation*) e estúdio de projeto inverso (*Circuit Design & Optimization*), gráficos SVG nativos (PSD e convergência), desfazer/refazer, comparação de cenários e assistente de importação de planilhas (*Planilha-modelo* e *Minha planilha*).
4. **Pacote Desktop Windows offline** (`coreminer.desktop`, `coreminer.spec`, `installer/coreminer.iss`): executável PyInstaller + instalador Inno Setup (`CoreMinerSim-Setup-<versão>.exe`) sem necessidade de internet ou privilégio de administrador.
5. **Ecossistema Educacional** (`central-de-ajuda/`, `coreminer-launch/`): Central de Ajuda estática em GitHub Pages (`https://rolympio.github.io/CoreMiner-Sim/`) com 14 aulas, catálogo de 55 equipamentos, glossário, diagnóstico de erros e 51 vídeos publicados no YouTube em PT, EN e ES.

---

## 2. Fatos Verificados (Snapshot `6469e75`)

| Atributo | Valor Verificado | Evidência |
|---|---|---|
| Versão Python (`pyproject.toml`) | `0.3.0` (última release publicada `v0.3.0` em 2026-12-14) | `pyproject.toml:3`, `gh release list` |
| Versão Frontend (`web/package.json`) | `0.1.0` (divergente do backend) | `web/package.json:3` |
| Equipamentos nativos registrados | **55** (24 originais + 31 biblioteca King) | `pyproject.toml:19-74`, `load_equipment_types()` |
| Rotas REST na API | **16** endpoints (`/api/*`) | `src/coreminer/api.py:93-263` |
| CLI de linha de comando | **Inexistente** (apenas launcher `desktop.py` com `--port`, `--no-browser`, `--testar-modelo`) | `pyproject.toml`, `src/coreminer/desktop.py:50-62` |
| Testes Python (`pytest`) | **425 passed**, 3 `@pytest.mark.slow` desmarcados, **95% cobertura** (5.057 instruções) | Execução real em 2026-12-20 (`uv run pytest`) |
| Tipagem e Lint Python | `mypy --strict`: **0 erros** em 85 arquivos; `ruff check`: **0 alertas** | Execução real em 2026-12-20 |
| Testes e Lint Frontend | `vitest`: **47/47 passed** (9 arquivos); `eslint --max-warnings 0` + `prettier`: **limpos** | Execução real em 2026-12-20 |
| Validação com dados industriais reais | **NÃO VALIDADO** (apenas verificação de software, sintética e *code-to-code* King Cap. 10) | `README.md:69-71`, `docs/models/README.md:3`, `spreadsheet.py:106` |
| Estado de licenciamento | **Em transição bloqueada por release gates:** `v0.1.0`–`v0.3.0` (`53c003c`) são **MIT** (irrevogável); `6469e75` introduz candidato **AGPL-3.0-only + licença comercial**, condicionado a `docs/licensing/RELEASE-GATES.md` | `LICENSE`, `LICENSING.md`, `docs/licensing/RELEASE-GATES.md` |

---

## 3. Mapa da Base de Conhecimento (`docs/knowledge/`)

Esta pasta é a **fonte de verdade curada e versionada** para agentes e desenvolvedores (construída sem sobrescrever a documentação histórica do repositório):

| Documento | Foco |
|---|---|
| `COREMINER_OVERVIEW.md` | Resumo executivo, fatos verificados e mapa da base de conhecimento |
| `ARCHITECTURE.md` | Camadas, dependências, API REST, frontend, empacotamento e CI/CD |
| `SCIENTIFIC_MODELS.md` | Inventário científico, status de maturidade e divergências literatura vs. código |
| `MATHEMATICAL_EQUATIONS.md` | Equações exatas implementadas nos equipamentos, solver, calibração e CCDS |
| `SOLVER_INTERNALS.md` | Grafo, detecção de ciclos DFS, Wegstein, resíduos, calibração e otimização |
| `DATA_MODEL.md` | `SizeGrid`, `Species`, `Stream`, `Project` JSON, `SimulationResult`, `DesignRequest` |
| `EQUIPMENT_CATALOG.md` | Catálogo estruturado de todos os **55** equipamentos nativos + modelos do usuário |
| `UNITS_AND_CONVENTIONS.md` | Unidades SI/industriais, malha granulométrica, química, nomenclatura e origens A–E |
| `VALIDATION_AND_BENCHMARKS.md` | Suíte de testes, benchmarks King Cap. 10, CCDS e evidências reais de execução |
| `KNOWN_LIMITATIONS.md` | Lacunas físicas, numéricas, arquiteturais, documentais e de licenciamento |
| `DEVELOPMENT_GUIDELINES.md` | Regras de engenharia, padrões de código, contratos de plugin e anti-drift |
| `SECURITY_REQUIREMENTS.md` | Superfície atual, riscos de `user_models`/planilhas/DoS e requisitos corporativos |
| `AI_INTEGRATION_READINESS.md` | Diagnóstico de maturidade (0–5), matriz de plataformas 2026 e caminho M365 Copilot |
| `GLOSSARY.md` | Glossário técnico de processamento mineral, solver e convenções do projeto |
| `PROJECT_HISTORY.md` | Linha do tempo verificada no Git (Flutter prototype → M0–M10 → King → CCDS → Licensing) |

---

## 4. Alerta de Drift na Documentação Raiz

Durante a auditoria de Fase Zero foram identificadas divergências importantes entre documentos antigos da raiz e o código real em `6469e75` (preservados sem alteração nesta fase para aprovação do mantenedor):

1. `ARCHITECTURE.md` (raiz) ainda afirma que SAG, moinho de barras, jigue, meio denso, separação magnética preditiva e classificação por densidade estão "fora" — todos já existem em `src/coreminer/equipments/`.
2. `docs/importacao-excel.md` ainda diz *"sem código"*, mas os Caminhos 1 (`template.py`) e 2 (`mapping.py`) já estão implementados e cobertos nas Aulas 13 e 14.
3. `CLAUDE.md` parou em 2026-12-08 (etapa M10).
4. `README.md` lista apenas ~15 equipamentos (omitindo 31 modelos King e o CCDS).

**Regra operacional:** em qualquer conflito entre documentos legados da raiz e o código-fonte, prevalece o código-fonte verificado em `src/coreminer/` e esta base curada em `docs/knowledge/`.
