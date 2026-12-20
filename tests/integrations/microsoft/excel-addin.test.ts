import assert from 'node:assert/strict';
import { describe, it } from 'node:test';

import {
  CoreMinerApiError,
  callCoreMinerMcpTool,
  checkCoreMinerHealth,
  type CoreMinerClientConfig,
} from '../../../integrations/excel/taskpane-client.ts';
import { PLANNED_CUSTOM_FUNCTIONS } from '../../../integrations/excel/src/coreminer-functions.ts';
import {
  buildSafeResultSheetName,
  formatNumberPtBr,
  formatResidualPtBr,
  matrixToCsvBase64,
  sanitizeCellForExcel,
} from '../../../integrations/excel/src/formatters.ts';
import { buildExportMatrix } from '../../../integrations/excel/src/office-bridge.ts';
import type { TraceableRunRecord } from '../../../integrations/excel/src/types.ts';

describe('Excel Add-in — formatação pt-BR e segurança OWASP', () => {
  it('formata números com vírgula decimal brasileira e resíduos em notação científica', () => {
    assert.equal(formatNumberPtBr(106.671556), '106,67');
    assert.equal(formatNumberPtBr(206.93832, 4), '206,9383');
    assert.equal(formatNumberPtBr(null), '—');
    assert.equal(formatResidualPtBr(0), '0,00');
    assert.equal(formatResidualPtBr(2.212e-9), '2,212e-9');
  });

  it('protege células textuais contra Excel Formula Injection (OWASP)', () => {
    assert.equal(sanitizeCellForExcel('=SUM(A1:A5)'), "'=SUM(A1:A5)");
    assert.equal(sanitizeCellForExcel('+cmd|" /C calc"!A0'), "'+cmd|\" /C calc\"!A0");
    assert.equal(sanitizeCellForExcel('-1+1'), "'-1+1");
    assert.equal(sanitizeCellForExcel('@HYPERLINK("http://evil")'), "'@HYPERLINK(\"http://evil\")");
    assert.equal(sanitizeCellForExcel('  =1+1'), "'  =1+1");
    assert.equal(sanitizeCellForExcel('\t=1+1'), "'\t=1+1");
    assert.equal(sanitizeCellForExcel('\n=1+1'), "'\n=1+1");
    assert.equal(sanitizeCellForExcel('Alimentação'), 'Alimentação');
    assert.equal(sanitizeCellForExcel(125.5), 125.5);
  });

  it('gera nome de nova aba único sem sobrescrever abas existentes e respeitando 31 chars', () => {
    const fixedDate = new Date(2026, 11, 20, 14, 30, 5);
    const first = buildSafeResultSheetName(['Feed', 'Overflow', 'Underflow'], fixedDate);
    assert.equal(first, 'CoreMiner_143005');
    const second = buildSafeResultSheetName(['CoreMiner_143005'], fixedDate);
    assert.equal(second, 'CoreMiner_143005_2');
    assert(second.length <= 31);
  });

  it('serializa matriz 2D em CSV UTF-8 Base64 preservando caracteres pt-BR', () => {
    const b64 = matrixToCsvBase64([
      ['Malha (µm)', 'Passante (%)'],
      [500, 100],
      [125, 80],
    ]);
    const decoded = Buffer.from(b64, 'base64').toString('utf8');
    assert(decoded.includes('Malha (µm);Passante (%)'));
    assert(decoded.includes('125;80'));
  });
});

describe('Excel Add-in — matriz de exportação rastreável e catálogo de funções', () => {
  it('monta matriz retangular com rastreabilidade, aviso científico e sanitização de fórmulas', () => {
    const record: TraceableRunRecord = {
      timestampIso: '2026-12-20T18:00:00.000Z',
      apiBaseUrl: 'https://localhost:3443/coreminer-api',
      sourceSheet: '=EVIL_SHEET',
      sourceAddress: 'A1:D15',
      operation: 'CoreMiner.Simulate',
      coreminerVersion: '0.3.0',
      validationNotice: 'Modelos não validados com dados industriais reais de planta.',
      elapsedMs: 12.4,
      securityWarnings: [
        {
          severity: 'warning',
          code: 'SUSPICIOUS_TEXT_IN_CELL',
          location: 'Underflow!D16',
          message: 'Texto suspeito detectado',
        },
      ],
      simulation: {
        iterations: 12,
        residual_history: [1e-9],
        global_residual_tph: 2.212e-9,
        unit_residual_tph: { ciclone: 1e-12 },
        warnings: ['+Aviso com sinal inicial'],
        unit_indicators: { ciclone: { 'Pressão (kPa)': 101.2 } },
        example_units: ['moinho'],
        feeds: [],
        streams: [
          {
            source: { unit: 'ciclone', port: 'overflow' },
            is_product: true,
            solids_tph: 100,
            water_tph: 240,
            solids_percent: 29.41,
            pulp_density_t_m3: 1.24,
            p80_um: 106.67,
            passing_percent: [100, 95],
            solids_by_species_tph: [100],
          },
        ],
      },
    };

    const matrix = buildExportMatrix(record);
    assert(matrix.length > 15);
    const width = matrix[0]?.length ?? 0;
    assert.equal(width, 7);
    assert(matrix.every((row) => row.length === width), 'Todas as linhas devem ter 7 colunas');
    const flat = matrix.flat().map(String);
    assert(flat.includes("'=EVIL_SHEET"), 'Nome de aba perigoso deve ser sanitizado');
    assert(flat.includes("'+Aviso com sinal inicial"), 'Aviso com + inicial deve ser sanitizado');
    assert(flat.includes('Underflow!D16'), 'Localização do alerta de segurança deve ser rastreada');
    assert(flat.some((c) => c.includes('não validados com dados industriais reais')));
  });

  it('declara as 5 funções planejadas delegadas exclusivamente ao backend oficial', () => {
    const names = PLANNED_CUSTOM_FUNCTIONS.map((f) => f.excelName);
    assert.deepEqual(names, [
      'COREMINER.INSPECTDATASET',
      'COREMINER.P80',
      'COREMINER.MASSBALANCE',
      'COREMINER.HYDROCYCLONE',
      'COREMINER.SIMULATE',
    ]);
  });
});

describe('Excel Add-in — tratamento explícito de erros do cliente HTTP/MCP (mocks)', () => {
  it('trata HTTP 403, erro JSON-RPC -32602, isError MCP e falha de rede', async () => {
    const makeCfg = (fetchImpl: typeof fetch): CoreMinerClientConfig => ({
      baseUrl: 'http://127.0.0.1:8000',
      getBearerToken: async () => '',
      fetchImpl,
    });

    await assert.rejects(
      callCoreMinerMcpTool(
        makeCfg(async () => new Response('Forbidden', { status: 403 })),
        'list_equipment_models',
        {},
      ),
      (err: unknown) => err instanceof CoreMinerApiError && err.statusCode === 403,
    );

    await assert.rejects(
      callCoreMinerMcpTool(
        makeCfg(
          async () =>
            new Response(
              JSON.stringify({ jsonrpc: '2.0', id: 1, error: { code: -32602, message: 'Inválido' } }),
              { status: 200 },
            ),
        ),
        'list_equipment_models',
        {},
      ),
      (err: unknown) => err instanceof CoreMinerApiError && err.rpcCode === -32602,
    );

    await assert.rejects(
      callCoreMinerMcpTool(
        makeCfg(
          async () =>
            new Response(
              JSON.stringify({
                jsonrpc: '2.0',
                id: 1,
                result: {
                  isError: true,
                  content: [
                    {
                      type: 'text',
                      text: JSON.stringify({
                        error_type: 'ValueError',
                        message: 'NON_MONOTONIC_PASSING',
                      }),
                    },
                  ],
                },
              }),
              { status: 200 },
            ),
        ),
        'import_dataset',
        {},
      ),
      /NON_MONOTONIC_PASSING/,
    );

    await assert.rejects(
      checkCoreMinerHealth(
        makeCfg(async () => {
          throw new TypeError('fetch failed');
        }),
      ),
      /Falha de rede/,
    );
  });
});
