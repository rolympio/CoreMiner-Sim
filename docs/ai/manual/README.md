# Manual do Usuário — CoreMiner AI Integration (PT-BR)

> **CoreMiner — AI-Ready Mineral Processing.**  
> *Scientific Simulation. Intelligent Engineering.*

**Versão de referência do código:** `main` (`1c10efe`, CoreMiner-Sim `0.3.0` em desenvolvimento pré-`v0.4.0`)  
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
| [03 — CLI, API Python e Servidor MCP](./03-cli-api-e-mcp.md) | Referência prática de todos os comandos `coreminer`, SDK Python (`import coreminer`) e servidor MCP `2025-03-26` (`stdio` e `POST /mcp`, 13 ferramentas tipadas) | Engenheiros, cientistas de dados e desenvolvedores |
| [04 — Integrações com Plataformas de IA e Excel](./04-integracoes-ia-e-excel.md) | Configuração passo a passo para **Claude Code / Desktop**, **OpenCode / modelos locais**, **GitHub Copilot (VS Code)**, **Excel Add-in (prévia local HTTPS)** e status honesto do **Microsoft 365 Copilot** | Usuários de agentes de IA e equipes técnicas |
| [05 — Segurança, Limites Científicos e FAQ](./05-seguranca-limites-e-faq.md) | Proteção de dados industriais (modo local `stdio`, bloqueio de `user_models`, Formula Injection), funcionalidades inexistentes (ex.: BILCO), limites dos modelos e solução de problemas | Administradores, revisores técnicos e usuários |

---

## Vídeo Tutoriais (*CoreMiner AI Academy*)

- **Currículo completo (48 videoaulas):** [academy/CURRICULUM.md](../../../academy/CURRICULUM.md)
- **Roteiros do Módulo 1 (Aulas 01–08):** [academy/scripts/modulo-01-roteiros.md](../../../academy/scripts/modulo-01-roteiros.md)
- **Estúdio reprodutível (Lemo-Opuscar + Manim):** [academy/videos/README.md](../../../academy/videos/README.md) — inclui o episódio piloto **EP01: Da Planilha Desorganizada ao Solver Oficial** com animações vetoriais Manim + direção Lemo-Opuscar + narração PT-BR e legendas `.srt`/`.vtt`.

---

## Transparência sobre Estado Atual de Validação

| Recurso | Estado Real na `main` (`1c10efe`) |
|---|---|
| API Python (`import coreminer`), CLI `coreminer`, 16 Skills, 20 demos locais | **Implementados e testados localmente** (`520 passed`, 94% cobertura; Gates 1 e 2 aguardando evidências complementares na Issue #54) |
| MCP Server (`stdio` e `POST /mcp`, 13 tools) | **Implementado com 100% de cobertura** + paridade `stdio == HTTP` (`0,0 µm`); conexão MCP `stdio` verificada em **Claude Code `2.1.332`** e **OpenCode `1.19.6`** (execução autônoma por LLM ainda não benchmarkada) |
| Excel Office.js Add-in (`integrations/excel/`) | **Prévia de desenvolvimento local** (HTTP e HTTPS TLS real validados; Nível 6 dentro do Excel Desktop permanece `PENDENTE`) |
| Microsoft 365 Copilot / Teams / SharePoint / Power Automate | **Bloqueado por ambiente corporativo** (requer tenant Entra ID + OAuth 2.1 — Gate 3) |
| Instalador oficial `v0.4.0` no GitHub Releases | **Ainda não publicado** (última release pública: `v0.3.0`; publicação aguarda encerramento dos Gates e `docs/licensing/RELEASE-GATES.md`) |
