---
name: coreminer-data-import
description: >-
  Interprets messy mineral processing spreadsheets and lab reports (.xlsx,
  .csv, .tsv, or agent-extracted tables from PDF/Word/images) into validated,
  cell-traceable CoreMiner-Sim feed datasets with unit conversion and
  log-linear sieve re-gridding. Always requires human confirmation before
  running simulations.
---

# CoreMiner Data Import

## Finalidade e Pré-requisitos
Importar dados granulométricos e de vazão desorganizados para o CoreMiner-Sim com rastreabilidade por célula, sem modificar o arquivo original e sem inventar valores ausentes.
- **Ferramentas:** MCP `inspect_dataset` + `import_dataset` ou CLI `coreminer import`.

## Fluxo Obrigatório
1. **Inspeção segura:** chame `inspect_dataset` (ou `coreminer import FILE --inspect --json`) para ler apenas a amostra inicial (`preview_rows`), detectar cabeçalho, colunas, unidades (`mm`/`µm`/`cm`, `% passante`, `% retido`, `t/h`, `kg/h`, `t/d`) e verificar `security_warnings` (*indirect prompt injection*).
2. **Mapeamento sem ambiguidade:** se houver dúvida entre `% passante acumulado`, `% retido acumulado` ou `% retido simples`, ou ausência de `total_solids_tph` / `water_tph`, **pergunte ao usuário** (nunca assuma silenciosamente).
3. **Extração determinística:** chame `import_dataset` especificando `size_col`, `value_col`, `first_data_row`, `size_unit`, `distribution_kind`, `total_solids_tph`, `water_tph` e `target_apertures_um`.
4. **Conferência humana:** apresente `p80_um`, `total_solids_tph`, `provenance` (`Aba!Célula`), `issues` e peça confirmação antes de simular.

## Exemplos de Prompts
- *"Inspecione `lab_moagem.xlsx`, converta a curva em mm e % passante acumulado para 200 t/h de sólidos e 100 t/h de água na malha padrão do CoreMiner."*
- *"Importe este CSV com separador `;` e vírgula decimal em `% retido acumulado` e mostre o P80 resultante antes de simular."*

## Limitações, Plataformas e Solução de Problemas
- **Formatos nativos:** `.xlsx`, `.csv`, `.tsv` (≤ 2 MB, máx. 2000 linhas × 100 colunas). Para PDF, Word, PowerPoint ou fotos, o agente deve extrair primeiro a tabela para CSV/JSON, classificar a confiança como `estimada` e obter confirmação humana antes de importar.
- **Re-malha:** interpolação log-linear sem extrapolação (aberturas fora da faixa medida usam clamp conservador com aviso `TARGET_GRID_OUTSIDE_MEASURED_RANGE`).
- **M365 Copilot:** exige servidor remoto `Streamable HTTP` ou Excel Add-in (`integrations/microsoft/`).
- **Erro comum:** `NON_MONOTONIC_PASSING` → confira se a coluna não está em `% retido` em vez de `% passante`.
