/**
 * Ponte desacoplada para Office.js (Excel.run).
 * Permite execução real dentro do Excel Desktop/Web e testes determinísticos com mocks em Node.
 *
 * GARANTIAS DE SEGURANÇA E INTEGRIDADE:
 * - Nunca modifica a planilha ou aba original do usuário.
 * - Toda exportação cria uma NOVA aba exclusiva (CoreMiner_HHMMSS).
 * - Todo texto exportado passa por sanitizeCellForExcel() contra Excel Formula Injection.
 */

import {
  buildSafeResultSheetName,
  formatNumberPtBr,
  formatResidualPtBr,
  sanitizeCellForExcel,
} from './formatters.ts';
import type { TraceableRunRecord, WorksheetRangeSnapshot } from './types.ts';

export interface ExcelHostBridge {
  isAvailable(): boolean;
  listWorksheetNames(): Promise<{ activeSheet: string; sheets: string[] }>;
  readSelectedRange(): Promise<WorksheetRangeSnapshot>;
  readWorksheetUsedRange(sheetName: string): Promise<WorksheetRangeSnapshot>;
  exportResultsToNewSheet(record: TraceableRunRecord): Promise<{ createdSheetName: string; rowCount: number }>;
}

/** Monta tabela retangular (linhas de mesmo comprimento) para gravação segura em nova aba. */
export function buildExportMatrix(record: TraceableRunRecord): Array<Array<string | number>> {
  const rows: Array<Array<string | number>> = [
    ['CoreMiner-Sim — Relatório Rastreável de Execução', '', '', '', '', '', ''],
    ['Aviso científico obrigatório', sanitizeCellForExcel(record.validationNotice), '', '', '', '', ''],
    ['Data/Hora (UTC ISO-8601)', sanitizeCellForExcel(record.timestampIso), '', '', '', '', ''],
    ['Versão do CoreMiner', sanitizeCellForExcel(record.coreminerVersion), '', '', '', '', ''],
    ['Endereço da API', sanitizeCellForExcel(record.apiBaseUrl), '', '', '', '', ''],
    ['Operação executada', sanitizeCellForExcel(record.operation), '', '', '', '', ''],
    ['Aba de origem (preservada)', sanitizeCellForExcel(record.sourceSheet), '', '', '', '', ''],
    ['Intervalo de origem', sanitizeCellForExcel(record.sourceAddress), '', '', '', '', ''],
    ['Tempo de execução (ms)', record.elapsedMs, '', '', '', '', ''],
    ['', '', '', '', '', '', ''],
  ];

  if (record.securityWarnings.length > 0) {
    rows.push(['Alertas de Segurança (Dados Não Confiáveis)', 'Código', 'Local', 'Mensagem', '', '', '']);
    for (const warn of record.securityWarnings) {
      rows.push([
        sanitizeCellForExcel(warn.severity.toUpperCase()),
        sanitizeCellForExcel(warn.code),
        sanitizeCellForExcel(warn.location),
        sanitizeCellForExcel(warn.message),
        '',
        '',
        '',
      ]);
    }
    rows.push(['', '', '', '', '', '', '']);
  }

  if (record.imported) {
    const imp = record.imported;
    rows.push(['Resumo da Importação Granulométrica', '', '', '', '', '', '']);
    rows.push(['Arquivo/Origem', sanitizeCellForExcel(imp.source_file), '', '', '', '', '']);
    rows.push(['Tipo de distribuição', sanitizeCellForExcel(imp.distribution_kind), '', '', '', '', '']);
    rows.push(['Sólidos totais (t/h)', imp.total_solids_tph, '', '', '', '', '']);
    rows.push(['Água (t/h)', imp.water_tph, '', '', '', '', '']);
    rows.push([
      'P80 calculado pelo núcleo (µm)',
      imp.p80_um !== null ? imp.p80_um : 'Não interpolável',
      '',
      '',
      '',
      '',
      '',
    ]);
    rows.push(['', '', '', '', '', '', '']);
  }

  if (record.simulation) {
    const sim = record.simulation;
    rows.push(['Convergência do Solver Oficial (Wegstein)', '', '', '', '', '', '']);
    rows.push(['Iterações', sim.iterations, '', '', '', '', '']);
    rows.push(['Resíduo global de massa (t/h)', sanitizeCellForExcel(formatResidualPtBr(sim.global_residual_tph)), '', '', '', '', '']);
    rows.push([
      'Equipamentos com parâmetros de exemplo',
      sanitizeCellForExcel(sim.example_units.length > 0 ? sim.example_units.join(', ') : 'Nenhum'),
      '',
      '',
      '',
      '',
      '',
    ]);
    rows.push(['', '', '', '', '', '', '']);

    rows.push([
      'Corrente',
      'Produto?',
      'Sólidos (t/h)',
      'Água (t/h)',
      '% sólidos',
      'Densidade polpa (t/m³)',
      'P80 (µm)',
    ]);
    for (const s of sim.streams) {
      rows.push([
        sanitizeCellForExcel(`${s.source.unit}.${s.source.port}`),
        s.is_product ? 'Sim' : 'Não',
        s.solids_tph,
        s.water_tph,
        s.solids_percent !== null ? s.solids_percent : '—',
        s.pulp_density_t_m3 !== null ? s.pulp_density_t_m3 : '—',
        s.p80_um !== null ? s.p80_um : '—',
      ]);
    }
    rows.push(['', '', '', '', '', '', '']);

    const indicatorEntries = Object.entries(sim.unit_indicators);
    if (indicatorEntries.length > 0) {
      rows.push(['Indicadores por Equipamento', 'Indicador', 'Valor', '', '', '', '']);
      for (const [unitId, metrics] of indicatorEntries) {
        for (const [metricName, metricValue] of Object.entries(metrics)) {
          rows.push([
            sanitizeCellForExcel(unitId),
            sanitizeCellForExcel(metricName),
            Number.isFinite(metricValue) ? metricValue : sanitizeCellForExcel(formatNumberPtBr(metricValue)),
            '',
            '',
            '',
            '',
          ]);
        }
      }
      rows.push(['', '', '', '', '', '', '']);
    }

    if (sim.warnings.length > 0) {
      rows.push(['Avisos Físicos / Operacionais do Solver', '', '', '', '', '', '']);
      for (const warning of sim.warnings) {
        rows.push([sanitizeCellForExcel(warning), '', '', '', '', '', '']);
      }
    }
  }

  return rows;
}

/** Verifica se o runtime Office.js + Excel está ativo na página atual. */
export function isOfficeExcelAvailable(): boolean {
  return (
    typeof globalThis !== 'undefined' &&
    typeof (globalThis as { Excel?: { run?: unknown } }).Excel?.run === 'function'
  );
}

/** Implementação real sobre Office.js (`Excel.run`). */
export function createOfficeExcelBridge(): ExcelHostBridge {
  return {
    isAvailable: isOfficeExcelAvailable,

    async listWorksheetNames(): Promise<{ activeSheet: string; sheets: string[] }> {
      if (!isOfficeExcelAvailable()) {
        throw new Error('Office.js / Excel não detectado neste navegador.');
      }
      return Excel.run(async (context) => {
        const sheets = context.workbook.worksheets;
        const active = sheets.getActiveWorksheet();
        sheets.load('items/name');
        active.load('name');
        await context.sync();
        return {
          activeSheet: active.name,
          sheets: sheets.items.map((item) => item.name),
        };
      });
    },

    async readSelectedRange(): Promise<WorksheetRangeSnapshot> {
      if (!isOfficeExcelAvailable()) {
        throw new Error('Office.js / Excel não detectado neste navegador.');
      }
      return Excel.run(async (context) => {
        const range = context.workbook.getSelectedRange();
        const sheet = range.worksheet;
        range.load(['address', 'values', 'rowCount', 'columnCount']);
        sheet.load('name');
        await context.sync();
        return {
          sheetName: sheet.name,
          address: range.address,
          rowCount: range.rowCount,
          columnCount: range.columnCount,
          values: range.values as unknown[][],
        };
      });
    },

    async readWorksheetUsedRange(sheetName: string): Promise<WorksheetRangeSnapshot> {
      if (!isOfficeExcelAvailable()) {
        throw new Error('Office.js / Excel não detectado neste navegador.');
      }
      return Excel.run(async (context) => {
        const sheet = context.workbook.worksheets.getItem(sheetName);
        const used = sheet.getUsedRangeOrNullObject(true);
        used.load(['isNullObject', 'address', 'values', 'rowCount', 'columnCount']);
        await context.sync();
        if (used.isNullObject) {
          throw new Error(`A aba "${sheetName}" está vazia.`);
        }
        return {
          sheetName,
          address: used.address,
          rowCount: used.rowCount,
          columnCount: used.columnCount,
          values: used.values as unknown[][],
        };
      });
    },

    async exportResultsToNewSheet(
      record: TraceableRunRecord,
    ): Promise<{ createdSheetName: string; rowCount: number }> {
      if (!isOfficeExcelAvailable()) {
        throw new Error('Office.js / Excel não detectado neste navegador.');
      }
      const matrix = buildExportMatrix(record);
      return Excel.run(async (context) => {
        const worksheets = context.workbook.worksheets;
        worksheets.load('items/name');
        await context.sync();
        const existingNames = worksheets.items.map((item) => item.name);
        const createdSheetName = buildSafeResultSheetName(existingNames);
        const newSheet = worksheets.add(createdSheetName);
        const colCount = matrix[0]?.length ?? 1;
        const target = newSheet.getRangeByIndexes(0, 0, matrix.length, colCount);
        target.values = matrix;
        target.format.autofitColumns();
        newSheet.activate();
        await context.sync();
        return { createdSheetName, rowCount: matrix.length };
      });
    },
  };
}
