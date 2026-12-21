# Catálogo de 21 Demonstrações Ponta a Ponta — CoreMiner AI Integration

Todas as 21 demonstrações executam **exclusivamente o núcleo matemático oficial do CoreMiner-Sim** (sem simular funcionalidades inexistentes), registrando entradas originais, hipóteses, modelo utilizado, resultado esperado, resultado obtido, tolerância e aviso de ausência de validação industrial real.

## Execução Completa Reproduzível

```bash
# Executar todas as 21 demonstrações e validar todas as tolerâncias
uv run python examples/ai/run_all_demos.py

# Executar uma demonstração específica (1 a 21)
uv run python examples/ai/run_all_demos.py --only 18

# Executar a demonstração 01 isolada (planilha desorganizada -> solver -> relatório .xlsx)
uv run python examples/ai/demo_01_messy_spreadsheet_e2e.py
```

## Índice das 21 Demonstrações Implementadas e Testadas

| # | Slug | Demonstração | Módulo / Modelo Oficial |
|---:|---|---|---|
| 1 | `messy_excel_e2e` | Planilha Excel desorganizada + prompt injection → solver → relatório `.xlsx` | `importers` + `ball_mill_pbm` + `plitt_cyclone` |
| 2 | `psd_analysis` | Distribuição granulométrica e re-malha log-linear | `importers.regrid_passing_to_classes` |
| 3 | `unit_conversion` | Conversão de unidades (`mm→µm`, `kg/h→t/h`) + preservação de `Fundo`/`Pan` | `importers.import_psd_dataset` |
| 4 | `incomplete_data` | Detecção de dados incompletos e PSD não-monotônica (sem inventar dados) | `importers.validate_psd_values` |
| 5 | `mass_balance` | Balanço de massa, água e espécies Fe/SiO₂ (`< 1e-12 t/h`) | `core.mixer` + `core.splitter` |
| 6 | `hydrocyclone_plitt` | Simulação de hidrociclone (Plitt 1976) | `grinding.plitt_cyclone` |
| 7 | `plitt_calibration` | Calibração dos fatores F1–F4 de Plitt | `calibration.calibrate_cyclone` |
| 8 | `ball_mill_grinding` | Moagem de bolas em circuito aberto (Herbst-Fuerstenau) | `grinding.ball_mill_hf` |
| 9 | `closed_grinding_circuit` | Circuito fechado de moagem com reciclo (Wegstein) | `example_project()` |
| 10 | `circulating_load` | Cálculo de carga circulante em circuito fechado | `example_project()` |
| 11 | `sensitivity_analysis` | Análise de sensibilidade determinística (F1 de Plitt) | `analysis.run_sensitivity` |
| 12 | `circuit_optimization_ccds` | Otimização energética (CCDS Etapa 1 experimental, `direct`) | `design.optimize.design_grinding` |
| 13 | `equipment_sizing` | Dimensionamento preliminar de moinho + bateria de ciclones | `design.mill` + `design.cyclone` |
| 14 | `magnetic_separation` | Separação magnética úmida (Tambor LIMS — King WDM2) | `concentration.wet_drum_magnetic` |
| 15 | `flotation_klimpel` | Flotação cinética (King MKLIM) | `concentration.flotation_klimpel` |
| 16 | `process_diagnostics` | Diagnóstico de gargalos hidráulicos (sobrepressão e *roping*) | `classification.cyclone_battery` |
| 17 | `excel_adapter` | Excel Adapter (template protegido + Minha planilha + mapeamento) | `template` + `mapping` |
| 18 | `mcp_real_client` | Subprocesso `stdio` e `POST /mcp` em memória com TestClient | `mcp_server` + `api` |
| 19 | `ai_agent_mcp_workflow` | Chamadas MCP locais por script, sem agente externo ou LLM | Cadeia `inspect → import → simulate` |
| 20 | `technical_report_export` | Exportação técnica `.xlsx` (5 abas) + `.csv` pt-BR (OWASP) | `spreadsheet.to_xlsx` + `to_csv` |
| 21 | `concentration_synthesis_mcp` | Síntese de concentração via MCP no itabirito real: termina em `no_feasible` porque P80 45 µm não é atingível com a cinética de exemplo (origem D) | MCP `synthesize_circuit` (rápido) |
