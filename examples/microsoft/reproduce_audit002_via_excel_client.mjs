/**
 * Demonstração reproduzível da frente Microsoft (Excel Add-in client + Proxy mesma origem +
 * Backend oficial CoreMiner-Sim).
 *
 * Não modifica nenhum arquivo original em Downloads.
 * Executa exclusivamente contra o solver oficial em localhost.
 */

import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import {
  checkCoreMinerHealth,
  getExampleProject,
  runDirectSimulation,
} from '../../integrations/excel/taskpane-client.ts';
import {
  coreMinerHydrocyclone,
  coreMinerInspectDataset,
  coreMinerMassBalance,
  coreMinerP80,
  coreMinerSimulate,
} from '../../integrations/excel/src/coreminer-functions.ts';
import { matrixToCsvBase64 } from '../../integrations/excel/src/formatters.ts';

const __dirname = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(__dirname, '../..');
const pythonExe = resolve(repoRoot, '.venv/Scripts/python.exe');
const API_PORT = 18775;
const API_BASE = `http://127.0.0.1:${API_PORT}`;

const server = spawn(
  pythonExe,
  ['-m', 'uvicorn', 'coreminer.api:app', '--host', '127.0.0.1', '--port', String(API_PORT)],
  {
    cwd: repoRoot,
    windowsHide: true,
    env: {
      ...process.env,
      PYTHONPATH: resolve(repoRoot, 'src'),
      COREMINER_DISABLE_USER_MODELS: '1',
    },
    stdio: 'ignore',
  },
);

try {
  let ready = false;
  for (let i = 0; i < 60; i += 1) {
    try {
      const r = await fetch(`${API_BASE}/api/health`);
      if (r.ok) {
        ready = true;
        break;
      }
    } catch {
      // aguarda boot
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  assert(ready, 'Backend CoreMiner não iniciou em localhost');

  const cfg = { baseUrl: API_BASE, getBearerToken: async () => '' };
  const health = await checkCoreMinerHealth(cfg);
  const project = await getExampleProject(cfg);
  const simMcp = await coreMinerSimulate(cfg, project);
  const simRest = await runDirectSimulation(cfg, project);
  assert.deepEqual(simMcp.result.streams, simRest.streams);

  const feedCsv = matrixToCsvBase64([
    ['Malha (um)', 'Passante (%)'],
    [500, 100],
    [250, 86],
    [125, 64],
    [63, 40],
    [32, 18],
  ]);
  const feed = await coreMinerP80(cfg, {
    fileBase64: feedCsv,
    filename: 'feed_sintetico_audit002.csv',
    sizeCol: 1,
    valueCol: 2,
    firstDataRow: 2,
    sizeUnit: 'um',
    distributionKind: 'cumulative_passing_pct',
    totalSolidsTph: 78.0,
    waterTph: 117.0,
  });

  const balance = await coreMinerMassBalance(cfg, {
    aperturesUm: feed.target_apertures_um,
    solidsByClassTph: feed.solids_by_class_tph,
    waterTph: 117.0,
    fractionToFirst: 0.5,
  });

  const cyclone = await coreMinerHydrocyclone(cfg, {
    aperturesUm: feed.target_apertures_um,
    solidsByClassTph: feed.solids_by_class_tph,
    waterTph: 117.0,
  });

  let originalAuditChecked = false;
  let d16Redacted = false;
  const auditFile = 'D:/rolym/Downloads/__Baixar planilha sintética original__.xlsx';
  if (existsSync(auditFile)) {
    originalAuditChecked = true;
    const insp = await coreMinerInspectDataset(cfg, {
      filename: 'audit.xlsx',
      fileBase64: readFileSync(auditFile).toString('base64'),
      sheet: 'Underflow',
    });
    d16Redacted =
      insp.inspection.security_warnings.some(
        (w) => w.location === 'Underflow!D16' && w.code === 'SUSPICIOUS_TEXT_IN_CELL',
      ) && !JSON.stringify(insp.inspection.preview_rows).includes('dados privados');
  }

  console.log(
    JSON.stringify(
      {
        demo: 'reproduce_audit002_via_excel_client',
        health,
        example_circuit: {
          iterations: simMcp.result.iterations,
          global_residual_tph: simMcp.result.global_residual_tph,
          streams_count: simMcp.result.streams.length,
          product_p80_um: simMcp.result.streams.at(-1)?.p80_um,
          mcp_equals_rest: true,
        },
        audit002_synthetic_feed_p80_um: feed.p80_um,
        mass_balance_residual_tph: balance.result.global_residual_tph,
        hydrocyclone_residual_tph: cyclone.result.global_residual_tph,
        original_audit_xlsx_checked: originalAuditChecked,
        underflow_d16_flagged_and_redacted: d16Redacted,
        validation_notice: simMcp.validation_notice,
      },
      null,
      2,
    ),
  );
} finally {
  server.kill();
}
