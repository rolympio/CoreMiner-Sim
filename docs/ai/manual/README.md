# Manual do Usuário — CoreMiner AI Integration (PT-BR)

> **CoreMiner — AI-Ready Mineral Processing.**  
> *Scientific Simulation. Intelligent Engineering.*

**Versão de referência do código:** `main` (`45f193e`, **CoreMiner-Sim `v0.4.0`** — inclui CCDS Etapa 2 e AI Integration Fase 1)  
**Aviso científico obrigatório:** *Os modelos matemáticos do CoreMiner-Sim são verificados em conservação de massa, consistência granulométrica e paridade code-to-code (King Cap. 10), mas **ainda não foram validados com dados industriais reais de planta**.*

---

## Princípio Fundamental

O CoreMiner AI Integration segue uma separação estrita de papéis:

1. **A IA interpreta, organiza e propõe** (lê planilhas desorganizadas, sugere mapeamentos de colunas/unidades e estrutura circuitos).
2. **O CoreMiner-Sim executa 100% dos cálculos científicos** (balanço de massa/água, curvas granulométricas `P80`, modelos dos 55 equipamentos nativos e convergência de reciclo via Wegstein).
3. **O engenheiro valida as hipóteses e decisões** (nenhum dado experimental é inventado; nenhuma hipótese é introduzida silenciosamente).

---

## Sumário do Manual

| Capítulo | Conteúdo | Público-alvo |
|---|---|---|
| [01 — Instalação e Início Rápido](./01-instalacao-e-inicio-rapido.md) | Requisitos, instalação via `uv`, verificação da CLI `coreminer`, execução do primeiro circuito e desinstalação | Todos os usuários |
| [02 — Planilha Desorganizada até a Simulação](./02-planilha-desorganizada-ate-simulacao.md) | Tutorial passo a passo: inspeção segura, bloqueio de `Prompt Injection` (`SUSPICIOUS_TEXT_IN_CELL`), rejeição de curva não monotônica (`NON_MONOTONIC_PASSING`), cálculo de `P80`, simulação oficial e exportação `.xlsx` | Engenheiros de processos, pesquisadores e estudantes |
| [03 — CLI, API Python e Servidor MCP](./03-cli-api-e-mcp.md) | Referência prática de todos os comandos `coreminer` (incl. `synthesize`), SDK Python (`import coreminer`) e servidor MCP `2025-03-26` (`stdio` e `POST /mcp`, **15 ferramentas tipadas**) | Engenheiros, cientistas de dados e desenvolvedores |
| [04 — Integrações com Plataformas de IA e Excel](./04-integracoes-ia-e-excel.md) | Visão geral rápida das integrações + índice completo para os **10 capítulos dedicados por plataforma de IA** | Usuários de agentes de IA e equipes técnicas |
| [Guia por Plataforma de IA (10 Capítulos Dedicados)](./plataformas/README.md) | Guias passo a passo individuais: **01 Microsoft 365 Copilot & Excel**, **02 Claude Code**, **03 OpenAI Codex**, **04 VS Code / Cursor / Windsurf**, **05 Google Antigravity & Gemini**, **06 ChatGPT**, **07 DeepSeek**, **08 Manus**, **09 OpenCode / Ollama / LM Studio**, **10 Muse (Editorial)** | Escolha direta da sua IA |
| [05 — Segurança, Limites Científicos e FAQ](./05-seguranca-limites-e-faq.md) | Proteção de dados industriais (modo local `stdio`, bloqueio de `user_models`, Formula Injection), funcionalidades inexistentes (ex.: BILCO), limites dos modelos e solução de problemas | Administradores, revisores técnicos e usuários |

---

## Vídeo Tutoriais (*CoreMiner AI Academy*)

- **Currículo completo (48 videoaulas):** [academy/CURRICULUM.md](../../../academy/CURRICULUM.md)
- **Roteiros do Módulo 1 (Aulas 01–08):** [academy/scripts/modulo-01-roteiros.md](../../../academy/scripts/modulo-01-roteiros.md)
- **Estúdio reprodutível (Lemo-Opuscar + Manim):** [academy/videos/README.md](../../../academy/videos/README.md) — inclui o episódio piloto **EP01: Da Planilha Desorganizada ao Solver Oficial** com animações vetoriais Manim + direção Lemo-Opuscar + narração PT-BR e legendas `.srt`/`.vtt`.

---

## Transparência sobre Estado Atual de Validação

| Recurso | Estado Real na `main` (`45f193e`, `v0.4.0`) |
|---|---|
| Instalador Windows **`CoreMinerSim-Setup-0.4.0.exe`** (GitHub Releases) | **Publicado em `2026-12-21`** (`40,35 MB`, inclui app desktop/web, backend FastAPI + `POST /mcp`, CCDS Etapa 1 e Etapa 2, `SagMill v2` e Capacidade v2; para CLI `coreminer` / `stdio` MCP e `skills/`, use também o ambiente `uv`) |
| API Python (`import coreminer`), CLI `coreminer`, 16 Skills, 20 demos locais | **Implementados e testados localmente** (Gates 1 e 2 aguardando evidências complementares na Issue #54) |
| MCP Server (`stdio` e `POST /mcp`, **15 tools** incl. `synthesize_circuit` e `list_topology_rules`) | **Implementado** + conexão MCP `stdio` verificada em **Claude Code `2.1.332`** e **OpenCode `1.19.6`** (execução autônoma por LLM ainda não benchmarkada) |
| Excel Office.js Add-in (`integrations/excel/`) | **Prévia de desenvolvimento local** (HTTP e HTTPS TLS real validados; Nível 6 dentro do Excel Desktop permanece `PENDENTE`) |
| Microsoft 365 Copilot / Teams / SharePoint / Power Automate | **Bloqueado por ambiente corporativo** (requer tenant Entra ID + OAuth 2.1 — Gate 3) |
