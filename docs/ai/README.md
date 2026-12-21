# CoreMiner AI Integration — Central de Documentação (`docs/ai/`)

> **CoreMiner — AI-Ready Mineral Processing.**  
> *Scientific Simulation. Intelligent Engineering.*

*English summary below / Estrutura preparada para tradução ao espanhol.*

---

## 1. Início Rápido (PT-BR)

```powershell
# 1. Instalar / sincronizar ambiente Python 3.12 (uv)
uv sync --locked

# 2. Verificar CLI oficial (55 equipamentos nativos)
uv run coreminer --version
uv run coreminer equipment --json

# 3. Executar a demonstração ponta a ponta (Planilha desorganizada -> MCP -> Solver -> Excel)
uv run python examples/ai/demo_01_messy_spreadsheet_e2e.py

# 4. Iniciar o servidor MCP local (modo stdio, air-gapped, user_models bloqueado)
uv run coreminer mcp

# 5. Iniciar API REST + MCP Streamable HTTP (/mcp) localmente em 127.0.0.1:8000
uv run uvicorn coreminer.api:app
```

## 2. Manual Completo, Guias e Referências

- **Manual Completo do Usuário (PT-BR, 5 capítulos):** [docs/ai/manual/README.md](./manual/README.md) (Instalação `v0.4.0`/`uv`, Planilha Desorganizada → Simulação, CLI/API/MCP, Integrações IA/Excel, Segurança e FAQ)
- **API Python Pública:** `import coreminer` (`src/coreminer/__init__.py` — livre de FastAPI; inclui `simulate`, `solve`, `run_sensitivity`, `calibrate_cyclone`, `design_grinding`, `synthesize_circuit`, `inspect_dataset`, `import_psd_dataset`, `to_xlsx`, `to_csv`).
- **CLI Oficial:** `coreminer --help` (`init`, `equipment`, `import`, `validate`, `simulate`, `sensitivity`, `calibrate`, `optimize`, `synthesize`, `benchmark`, `export`, `report`, `mcp`).
- **MCP Server Oficial (`coreminer-mcp`):** protocolo JSON-RPC 2.0 `2025-03-26`, 15 tools tipadas (inclui `synthesize_circuit`, com tetos de 120 s e 40 candidatos no servidor, e `list_topology_rules`), transportes `stdio` e `Streamable HTTP` (`POST /mcp`).
- **Catálogo de 16 Agent Skills (Usuário Final):** [skills/README.md](../../skills/README.md)
- **Integrações & Matriz de Compatibilidade:** [integrations/README.md](../../integrations/README.md) (Microsoft 365 Copilot, Excel Add-in, Copilot Studio, GitHub Copilot, Claude, ChatGPT, Gemini/Antigravity, OpenCode + Ollama/vLLM air-gapped).
- **Casos de Demonstração:** [examples/ai/README.md](../../examples/ai/README.md)
- **Academia CoreMiner AI (48 aulas + Estúdio Lemo-Opuscar/Manim):** [academy/CURRICULUM.md](../../academy/CURRICULUM.md) | [academy/videos/README.md](../../academy/videos/README.md)
- **Segurança & Privacidade:** `COREMINER_DISABLE_USER_MODELS=1` obrigatório em rede/MCP; defesa contra Excel Formula Injection, CSV Injection, Zip-Bomb e Indirect Prompt Injection; modo local `stdio` sem rede disponível.
- **Aviso Científico Obrigatório:** *Modelos verificados em conservação de massa e paridade code-to-code (King Cap. 10), mas **não validados com dados industriais reais de planta**.*

---

## 3. Quick Start (English)

CoreMiner-Sim provides a **Core-First / Single Source of Truth** AI integration layer over its official steady-state mineral processing solver (55 native equipment models):
- **Python SDK:** `import coreminer` (zero FastAPI/UI imports).
- **CLI:** `uv run coreminer simulate project.json --json` | `uv run coreminer mcp`.
- **MCP Server:** `stdio` (local) and `Streamable HTTP` (`POST /mcp`) exposing 15 typed tools (including CCDS Stage 2 `synthesize_circuit` and `list_topology_rules`) with strict Pydantic validation, cell-level spreadsheet provenance, and mandatory non-validation disclaimers.
- **Microsoft 365 Copilot & Excel:** phased hybrid packages under `integrations/microsoft/`, `integrations/excel/`, and `integrations/copilot-studio/` (pending authorized corporate tenant validation).
