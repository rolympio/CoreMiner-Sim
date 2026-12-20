---
name: coreminer-excel-assistant
description: >-
  Guides end-to-end spreadsheet workflows with CoreMiner-Sim: inspecting
  unstructured Excel/CSV lab sheets, confirming units and sieve grids, running
  the official solver, and returning clean 5-sheet .xlsx results ready for
  Microsoft Excel or the CoreMiner Excel Task Pane Add-in.
---

# CoreMiner Excel Assistant

## Finalidade e Pré-requisitos
Conduzir o fluxo completo *Planilha Excel/CSV desorganizada → interpretação → validação → CoreMiner real → relatório Excel reproduzível*.
- **Ferramentas:** MCP `inspect_dataset`, `import_dataset`, `run_simulation`, `export_project_report` (ou CLI `coreminer import` / `simulate` / `export` / Add-in `integrations/excel/`).

## Procedimento
1. Inspecione a planilha com `inspect_dataset` (nunca carregue arquivos confidenciais de terceiros em nuvem pública sem autorização/ZDR).
2. Confirme com o engenheiro: aba, linha inicial, unidade de malha (`mm`/`µm`/`cm`), tipo de dado (`% passante`, `% retido`, `t/h`, `kg/h`, `t/d`), `total_solids_tph` e `water_tph`.
3. Importe com `import_dataset`, exiba o resumo (`p80_um`, rastreabilidade `Aba!Célula`, `issues`) e peça confirmação humana.
4. Monte/atualize o `Project`, execute `run_simulation` e gere o `.xlsx` final via `export_project_report(format="xlsx")`.

## Nota de Segurança Excel
- Todas as exportações `.xlsx` e `.csv` do CoreMiner aplicam proteção contra Formula/CSV Injection; nunca desabilite essa sanitização.
- *Python in Excel* bloqueia rede externa; use o **Excel Task Pane Add-in (`integrations/excel/`)** ou a CLI/MCP local.
