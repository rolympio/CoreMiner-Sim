---
name: coreminer-report
description: >-
  Generates traceable CoreMiner-Sim technical reports in Excel (.xlsx, 5
  sheets), pt-BR CSV, and Markdown (export_project_report / coreminer export /
  coreminer report) including model versions, SHA-256, mass residuals,
  warnings, and non-validation notices.
---

# CoreMiner Report

## Finalidade e Pré-requisitos
Exportar resultados reais de simulação com rastreabilidade completa (versão, SHA-256 dos modelos, iterações, resíduos, avisos e parâmetros).
- **Ferramentas:** MCP `export_project_report` ou CLI `coreminer export PROJECT.json --format xlsx|csv --out FILE` e `coreminer report PROJECT.json --out report.md`.

## Procedimento
1. Garanta que o relatório seja gerado a partir do `Project` validado passando pelo solver oficial (nunca transcrever números manualmente de memória).
2. No `.xlsx`, confirme ao usuário a presença das 5 abas oficiais (`Resumo e Avisos`, `Correntes`, `Passante (%)`, `Indicadores por Equipamento`, `Parâmetros`).
3. Preserve sempre os avisos de `example_units`, `warnings` e *"Modelo não calibrado nem validado em planta."*
