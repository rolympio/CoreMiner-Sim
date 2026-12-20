# Casos de Demonstração — CoreMiner AI Integration (`examples/ai/`)

## Demonstração Prioritária Ponta a Ponta (Executável Hoje)
- **[demo_01_messy_spreadsheet_e2e.py](./demo_01_messy_spreadsheet_e2e.py)**:
  *Planilha `.xlsx` sintética desorganizada (mm, pt-BR, subtotal, texto malicioso de prompt injection) → `inspect_dataset` (MCP) → `import_dataset` (conversão + re-malha log-linear + rastreabilidade por célula) → `validate_flowsheet` → `run_simulation` (solver oficial Wegstein) → `export_project_report` (`.xlsx` 5 abas).*
  - Execução: `uv run --no-sync python examples/ai/demo_01_messy_spreadsheet_e2e.py`
  - Verificado automaticamente em `tests/test_ai_demos.py` (incluindo teste de equivalência numérica entre **Python API**, **CLI**, **REST API** e **MCP Server**).

## Catálogo Progressivo dos 20 Casos de Demonstração (Roadmap)

| # | Caso | Status Atual |
|---|---|---|
| 1 | Importação de planilha granulométrica desorganizada (`.xlsx` + prompt injection) | **Implementado e testado** (`demo_01_messy_spreadsheet_e2e.py`) |
| 2–3 | Importação de PDF / tabela de fotografia | Dependente de extração multimodal prévia pelo agente → `import_dataset` |
| 4 | Conversão de unidades industriais (`mm`/`µm`/`cm`, `kg/h`/`t/d`/`t/h`, `% passante`/`retido`) | **Implementado e testado** (`tests/test_importers.py`) |
| 5–6 | Balanço de massa simples e circuito com reciclo | **Implementado e testado** (`tests/test_ai_demos.py`, `coreminer benchmark`) |
| 7 | Reconciliação estatística de dados (BILCO) | **Planejado (Fase 4)** — checagem de resíduos ativa hoje |
| 8–9 | Simulação de hidrociclone Plitt e calibração F1–F4 | **Implementado e testado** (`coreminer calibrate` / MCP `run_calibration`) |
| 10–14 | Moagem, circuito fechado, classificação, separação magnética e flotação | **Implementado e testado** (`example_project`, `iron_ore_project`, 55 modelos) |
| 15–17 | Análise de sensibilidade, otimização energética (CCDS) e comparação de circuitos | **Implementado e testado** (`coreminer sensitivity`, `coreminer optimize`) |
| 18 | Execução por Microsoft 365 Copilot | **Pendente de validação em tenant M365 corporativo autorizado** |
| 19–20 | Execução por Claude, ChatGPT, Antigravity e OpenCode local | **MCP 2025-03-26 validado** (`tests/test_mcp_server.py`, `integrations/`) |
