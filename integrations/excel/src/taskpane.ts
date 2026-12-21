/**
 * Controlador do painel lateral Office.js do CoreMiner-Sim.
 * Toda renderização de dados externos usa estritamente `textContent` (proteção XSS).
 * Todo cálculo físico é delegado ao backend oficial do CoreMiner-Sim.
 */

import {
  checkCoreMinerHealth,
  getExampleProject,
  type CoreMinerClientConfig,
} from '../taskpane-client.ts';
import {
  coreMinerHydrocyclone,
  coreMinerInspectDataset,
  coreMinerMassBalance,
  coreMinerP80,
  coreMinerSimulate,
} from './coreminer-functions.ts';
import { formatNumberPtBr, formatResidualPtBr, matrixToCsvBase64 } from './formatters.ts';
import { createOfficeExcelBridge, type ExcelHostBridge } from './office-bridge.ts';
import type {
  DistributionKind,
  ImportedPsdDataset,
  InspectDatasetToolResult,
  RunSimulationToolResult,
  SizeUnit,
  TraceableRunRecord,
  ValidationIssue,
  WorksheetRangeSnapshot,
} from './types.ts';

interface AppState {
  backendVersion: string;
  sourceSheet: string;
  sourceAddress: string;
  sourceFilename: string;
  sourceBase64: string | null;
  lastInspection: InspectDatasetToolResult | null;
  lastImported: ImportedPsdDataset | null;
  lastSimulation: RunSimulationToolResult | null;
  lastRecord: TraceableRunRecord | null;
}

const state: AppState = {
  backendVersion: 'desconhecida',
  sourceSheet: '—',
  sourceAddress: '—',
  sourceFilename: 'selecao_excel.csv',
  sourceBase64: null,
  lastInspection: null,
  lastImported: null,
  lastSimulation: null,
  lastRecord: null,
};

const bridge: ExcelHostBridge = createOfficeExcelBridge();

function byId<T extends HTMLElement>(id: string): T {
  const el = document.getElementById(id);
  if (!el) {
    throw new Error(`Elemento obrigatório ausente no DOM: #${id}`);
  }
  return el as T;
}

function parsePtBrNumber(raw: string): number | null {
  const trimmed = raw.trim();
  if (!trimmed) {
    return null;
  }
  const normalized =
    trimmed.includes(',') && trimmed.includes('.')
      ? trimmed.replace(/\./g, '').replace(',', '.')
      : trimmed.replace(',', '.');
  const parsed = Number(normalized);
  return Number.isFinite(parsed) ? parsed : Number.NaN;
}

function setStatus(message: string): void {
  byId<HTMLDivElement>('live-status').textContent = message;
  const alertEl = byId<HTMLDivElement>('live-alert');
  alertEl.hidden = true;
  alertEl.textContent = '';
}

function setError(message: string): void {
  const alertEl = byId<HTMLDivElement>('live-alert');
  alertEl.textContent = message;
  alertEl.hidden = false;
  byId<HTMLDivElement>('live-status').textContent = '';
}

function getClientConfig(): CoreMinerClientConfig {
  const baseUrlInput = byId<HTMLInputElement>('api-base-url');
  const tokenInput = byId<HTMLInputElement>('bearer-token');
  const baseUrl = baseUrlInput.value.trim();
  if (!baseUrl) {
    baseUrlInput.setAttribute('aria-invalid', 'true');
    baseUrlInput.focus();
    throw new Error('Informe o endereço da API CoreMiner.');
  }
  baseUrlInput.removeAttribute('aria-invalid');
  return {
    baseUrl,
    getBearerToken: async () => tokenInput.value.trim(),
  };
}

function renderSecurityWarnings(warnings: ValidationIssue[]): void {
  const box = byId<HTMLDivElement>('security-warnings-box');
  const list = byId<HTMLUListElement>('security-warnings-list');
  list.replaceChildren();
  if (warnings.length === 0) {
    box.hidden = true;
    return;
  }
  for (const w of warnings) {
    const li = document.createElement('li');
    li.textContent = `[${w.code}] ${w.location}: ${w.message}`;
    list.appendChild(li);
  }
  box.hidden = false;
}

function renderPreviewTable(rows: string[][]): void {
  const container = byId<HTMLDivElement>('preview-container');
  const thead = byId<HTMLTableSectionElement>('preview-thead');
  const tbody = byId<HTMLTableSectionElement>('preview-tbody');
  thead.replaceChildren();
  tbody.replaceChildren();

  if (rows.length === 0) {
    container.hidden = true;
    return;
  }
  const maxCols = Math.max(...rows.map((r) => r.length), 1);
  const headRow = document.createElement('tr');
  const corner = document.createElement('th');
  corner.scope = 'col';
  corner.textContent = 'Linha';
  headRow.appendChild(corner);
  for (let c = 1; c <= maxCols; c += 1) {
    const th = document.createElement('th');
    th.scope = 'col';
    th.textContent = `Col ${c}`;
    headRow.appendChild(th);
  }
  thead.appendChild(headRow);

  rows.forEach((row, idx) => {
    const tr = document.createElement('tr');
    const rowTh = document.createElement('th');
    rowTh.scope = 'row';
    rowTh.textContent = String(idx + 1);
    tr.appendChild(rowTh);
    for (let c = 0; c < maxCols; c += 1) {
      const td = document.createElement('td');
      td.textContent = row[c] ?? '';
      tr.appendChild(td);
    }
    tbody.appendChild(tr);
  });
  container.hidden = false;
}

function renderSimulation(simRes: RunSimulationToolResult, operation: string): void {
  state.lastSimulation = simRes;
  const sim = simRes.result;
  const meta = byId<HTMLDivElement>('sim-meta');
  meta.replaceChildren();

  const lines = [
    `Operação: ${operation}`,
    `Iterações Wegstein: ${sim.iterations} | Resíduo global: ${formatResidualPtBr(sim.global_residual_tph)} t/h | Tempo: ${formatNumberPtBr(simRes.elapsed_ms)} ms`,
    `Versão CoreMiner: ${simRes.coreminer_version} | Parâmetros de exemplo: ${sim.example_units.length > 0 ? sim.example_units.join(', ') : 'nenhum'}`,
    simRes.validation_notice,
  ];
  for (const text of lines) {
    const p = document.createElement('p');
    p.style.margin = '0.2rem 0';
    p.textContent = text;
    meta.appendChild(p);
  }
  meta.hidden = false;

  const warnBox = byId<HTMLDivElement>('sim-warnings-box');
  const warnList = byId<HTMLUListElement>('sim-warnings-list');
  warnList.replaceChildren();
  if (sim.warnings.length > 0) {
    for (const w of sim.warnings) {
      const li = document.createElement('li');
      li.textContent = w;
      warnList.appendChild(li);
    }
    warnBox.hidden = false;
  } else {
    warnBox.hidden = true;
  }

  const streamsBody = byId<HTMLTableSectionElement>('streams-tbody');
  streamsBody.replaceChildren();
  for (const s of sim.streams) {
    const tr = document.createElement('tr');
    const cells = [
      `${s.source.unit}.${s.source.port}${s.is_product ? ' (produto)' : ''}`,
      formatNumberPtBr(s.solids_tph),
      formatNumberPtBr(s.water_tph),
      s.solids_percent !== null ? `${formatNumberPtBr(s.solids_percent)}%` : '—',
      formatNumberPtBr(s.p80_um),
    ];
    cells.forEach((txt, i) => {
      const cell = i === 0 ? document.createElement('th') : document.createElement('td');
      if (i === 0) {
        (cell as HTMLTableCellElement).scope = 'row';
      }
      cell.textContent = txt;
      tr.appendChild(cell);
    });
    streamsBody.appendChild(tr);
  }
  byId<HTMLDivElement>('streams-container').hidden = false;

  const indBody = byId<HTMLTableSectionElement>('indicators-tbody');
  indBody.replaceChildren();
  let indCount = 0;
  for (const [unitId, metrics] of Object.entries(sim.unit_indicators)) {
    for (const [k, v] of Object.entries(metrics)) {
      const tr = document.createElement('tr');
      const u = document.createElement('th');
      u.scope = 'row';
      u.textContent = unitId;
      const m = document.createElement('td');
      m.textContent = k;
      const val = document.createElement('td');
      val.textContent = formatNumberPtBr(v);
      tr.append(u, m, val);
      indBody.appendChild(tr);
      indCount += 1;
    }
  }
  byId<HTMLDivElement>('indicators-container').hidden = indCount === 0;

  state.lastRecord = {
    timestampIso: new Date().toISOString(),
    apiBaseUrl: byId<HTMLInputElement>('api-base-url').value.trim(),
    sourceSheet: state.sourceSheet,
    sourceAddress: state.sourceAddress,
    operation,
    coreminerVersion: simRes.coreminer_version,
    validationNotice: simRes.validation_notice,
    elapsedMs: simRes.elapsed_ms,
    simulation: sim,
    imported: state.lastImported ?? undefined,
    securityWarnings: state.lastInspection?.inspection.security_warnings ?? [],
  };
  byId<HTMLButtonElement>('btn-export-sheet').disabled = !bridge.isAvailable();
}

function applySnapshot(snap: WorksheetRangeSnapshot): void {
  state.sourceSheet = snap.sheetName;
  state.sourceAddress = snap.address;
  state.sourceFilename = `${snap.sheetName.replace(/[^a-zA-Z0-9_-]/g, '_')}.csv`;
  state.sourceBase64 = matrixToCsvBase64(snap.values);
  byId<HTMLParagraphElement>('selection-summary').textContent =
    `Intervalo lido (somente leitura): aba "${snap.sheetName}", endereço ${snap.address} (${snap.rowCount}×${snap.columnCount}).`;
}

function setupEventHandlers(): void {
  const hostBadge = byId<HTMLSpanElement>('host-badge');
  if (bridge.isAvailable()) {
    hostBadge.textContent = 'Excel Office.js conectado';
    hostBadge.dataset.state = 'office';
  } else {
    hostBadge.textContent = 'Modo navegador local (sem Excel host)';
    hostBadge.dataset.state = 'browser';
  }

  byId<HTMLFormElement>('connection-form').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    try {
      setStatus('Testando conectividade REST (/api/health) e MCP (/mcp)…');
      const health = await checkCoreMinerHealth(getClientConfig());
      state.backendVersion = health.version;
      byId<HTMLParagraphElement>('conn-summary').textContent =
        `Conectado: CoreMiner v${health.version} | MCP ${health.mcpProtocolVersion} (${health.mcpToolsCount} ferramentas oficiais).`;
      setStatus('Conexão com o backend oficial validada com sucesso.');
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  });

  byId<HTMLButtonElement>('btn-list-sheets').addEventListener('click', async () => {
    try {
      setStatus('Lendo nomes das abas da pasta de trabalho…');
      const { activeSheet, sheets } = await bridge.listWorksheetNames();
      const sel = byId<HTMLSelectElement>('sheet-select');
      sel.replaceChildren();
      for (const name of sheets) {
        const opt = document.createElement('option');
        opt.value = name;
        opt.textContent = name === activeSheet ? `${name} (ativa)` : name;
        opt.selected = name === activeSheet;
        sel.appendChild(opt);
      }
      setStatus(`${sheets.length} abas encontradas (ativa: ${activeSheet}).`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  });

  byId<HTMLButtonElement>('btn-read-selection').addEventListener('click', async () => {
    try {
      setStatus('Lendo intervalo selecionado no Excel…');
      const snap = await bridge.readSelectedRange();
      applySnapshot(snap);
      setStatus(`Intervalo ${snap.address} carregado. Execute "Inspecionar dados no CoreMiner".`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  });

  byId<HTMLButtonElement>('btn-read-sheet').addEventListener('click', async () => {
    try {
      const sheetName = byId<HTMLSelectElement>('sheet-select').value;
      if (!sheetName) {
        throw new Error('Selecione uma aba antes de ler.');
      }
      setStatus(`Lendo dados utilizados da aba "${sheetName}"…`);
      const snap = await bridge.readWorksheetUsedRange(sheetName);
      applySnapshot(snap);
      setStatus(`Aba "${sheetName}" carregada em modo somente leitura.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  });

  byId<HTMLInputElement>('local-file-input').addEventListener('change', async (ev) => {
    const input = ev.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) {
      return;
    }
    try {
      const bytes = new Uint8Array(await file.arrayBuffer());
      let binary = '';
      for (const b of bytes) {
        binary += String.fromCharCode(b);
      }
      state.sourceBase64 = btoa(binary);
      state.sourceFilename = file.name;
      state.sourceSheet = file.name;
      state.sourceAddress = 'Arquivo local (cópia em memória)';
      byId<HTMLParagraphElement>('selection-summary').textContent =
        `Arquivo carregado em memória (original intacto): ${file.name} (${file.size} bytes).`;
      setStatus('Arquivo pronto para inspeção no CoreMiner.');
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  });

  byId<HTMLButtonElement>('btn-inspect').addEventListener('click', async () => {
    try {
      if (!state.sourceBase64) {
        throw new Error('Leia um intervalo/aba do Excel ou selecione um arquivo antes de inspecionar.');
      }
      setStatus('Inspecionando planilha no servidor MCP oficial (inspect_dataset)…');
      const result = await coreMinerInspectDataset(getClientConfig(), {
        fileBase64: state.sourceBase64,
        filename: state.sourceFilename,
      });
      state.lastInspection = result;
      const insp = result.inspection;
      renderSecurityWarnings(insp.security_warnings);
      renderPreviewTable(insp.preview_rows);

      if (insp.suggested_size_col) {
        byId<HTMLInputElement>('map-size-col').value = String(insp.suggested_size_col);
      }
      if (insp.suggested_value_col) {
        byId<HTMLInputElement>('map-value-col').value = String(insp.suggested_value_col);
      }
      if (insp.suggested_header_row) {
        byId<HTMLInputElement>('map-first-row').value = String(insp.suggested_header_row + 1);
      }
      if (insp.suggested_size_unit) {
        byId<HTMLSelectElement>('map-size-unit').value = insp.suggested_size_unit;
      }
      if (insp.suggested_kind) {
        byId<HTMLSelectElement>('map-kind').value = insp.suggested_kind;
      }
      const warnSuffix =
        insp.security_warnings.length > 0
          ? ` Atenção: ${insp.security_warnings.length} alerta(s) de segurança detectado(s).`
          : '';
      setStatus(
        `Inspeção concluída (${insp.row_count_scanned} linhas × ${insp.col_count_scanned} colunas).${warnSuffix}`,
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  });

  byId<HTMLFormElement>('mapping-form').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    try {
      if (!state.sourceBase64) {
        throw new Error('Carregue e inspecione os dados antes de importar.');
      }
      const confirmBox = byId<HTMLInputElement>('map-human-confirm');
      if (!confirmBox.checked) {
        confirmBox.setAttribute('aria-invalid', 'true');
        confirmBox.focus();
        throw new Error('A confirmação humana do mapeamento e das unidades é obrigatória.');
      }
      confirmBox.removeAttribute('aria-invalid');

      const totalSolids = parsePtBrNumber(byId<HTMLInputElement>('map-solids-tph').value);
      const waterTph = parsePtBrNumber(byId<HTMLInputElement>('map-water-tph').value) ?? 0;
      if (Number.isNaN(totalSolids) || Number.isNaN(waterTph)) {
        throw new Error('Informe números válidos em sólidos (t/h) e água (t/h).');
      }
      const lastRowRaw = byId<HTMLInputElement>('map-last-row').value.trim();
      setStatus('Validando curva granulométrica e calculando P80 no núcleo oficial…');
      const imported = await coreMinerP80(getClientConfig(), {
        fileBase64: state.sourceBase64,
        filename: state.sourceFilename,
        sizeCol: Number(byId<HTMLInputElement>('map-size-col').value),
        valueCol: Number(byId<HTMLInputElement>('map-value-col').value),
        firstDataRow: Number(byId<HTMLInputElement>('map-first-row').value),
        lastDataRow: lastRowRaw ? Number(lastRowRaw) : null,
        sizeUnit: byId<HTMLSelectElement>('map-size-unit').value as SizeUnit,
        distributionKind: byId<HTMLSelectElement>('map-kind').value as DistributionKind,
        totalSolidsTph: totalSolids,
        waterTph,
      });
      state.lastImported = imported;
      const box = byId<HTMLDivElement>('import-summary-box');
      box.replaceChildren();
      const summaryLines = [
        `P80 calculado pelo núcleo CoreMiner: ${formatNumberPtBr(imported.p80_um)} µm`,
        `Sólidos: ${formatNumberPtBr(imported.total_solids_tph)} t/h | Água: ${formatNumberPtBr(imported.water_tph)} t/h | Células rastreadas: ${imported.provenance.length}`,
        `Aberturas (µm): ${imported.target_apertures_um.map((a) => formatNumberPtBr(a)).join('; ')}`,
      ];
      for (const line of summaryLines) {
        const p = document.createElement('p');
        p.style.margin = '0.2rem 0';
        p.textContent = line;
        box.appendChild(p);
      }
      box.hidden = false;
      setStatus('Granulometria validada e importada com rastreabilidade pelo solver oficial.');
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  });

  byId<HTMLButtonElement>('btn-sim-example').addEventListener('click', async () => {
    try {
      setStatus('Executando circuito demonstrativo oficial no solver Wegstein…');
      const cfg = getClientConfig();
      const project = await getExampleProject(cfg);
      const simRes = await coreMinerSimulate(cfg, project);
      renderSimulation(simRes, 'CoreMiner.Simulate (projeto exemplo oficial)');
      setStatus('Simulação concluída pelo solver oficial.');
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  });

  byId<HTMLButtonElement>('btn-sim-cyclone').addEventListener('click', async () => {
    try {
      if (!state.lastImported) {
        throw new Error('Valide e importe uma granulometria na etapa 3 antes de simular o ciclone.');
      }
      setStatus('Simulando hidrociclone Plitt no solver oficial…');
      const simRes = await coreMinerHydrocyclone(getClientConfig(), {
        aperturesUm: state.lastImported.target_apertures_um,
        solidsByClassTph: state.lastImported.solids_by_class_tph,
        waterTph: state.lastImported.water_tph > 0 ? state.lastImported.water_tph : 150,
      });
      renderSimulation(simRes, 'CoreMiner.Hydrocyclone (grinding.plitt_cyclone)');
      setStatus('Simulação de hidrociclone concluída pelo solver oficial.');
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  });

  byId<HTMLButtonElement>('btn-sim-balance').addEventListener('click', async () => {
    try {
      if (!state.lastImported) {
        throw new Error('Valide e importe uma granulometria na etapa 3 antes de simular o balanço.');
      }
      setStatus('Simulando balanço de massa 50/50 no solver oficial…');
      const simRes = await coreMinerMassBalance(getClientConfig(), {
        aperturesUm: state.lastImported.target_apertures_um,
        solidsByClassTph: state.lastImported.solids_by_class_tph,
        waterTph: state.lastImported.water_tph,
        fractionToFirst: 0.5,
      });
      renderSimulation(simRes, 'CoreMiner.MassBalance (divisor 50/50)');
      setStatus('Balanço de massa concluído pelo solver oficial.');
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  });

  byId<HTMLButtonElement>('btn-export-sheet').addEventListener('click', async () => {
    try {
      if (!state.lastRecord) {
        throw new Error('Execute uma simulação antes de exportar.');
      }
      setStatus('Exportando resultados rastreáveis para nova aba no Excel…');
      const { createdSheetName, rowCount } = await bridge.exportResultsToNewSheet(state.lastRecord);
      byId<HTMLParagraphElement>('export-summary').textContent =
        `Exportado com proteção contra Formula Injection para a nova aba "${createdSheetName}" (${rowCount} linhas). Aba original preservada.`;
      setStatus(`Nova aba "${createdSheetName}" criada com sucesso.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    }
  });
}

function bootstrap(): void {
  if (typeof Office !== 'undefined' && typeof Office.onReady === 'function') {
    Office.onReady(() => {
      setupEventHandlers();
    });
  } else if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', setupEventHandlers);
  } else {
    setupEventHandlers();
  }
}

bootstrap();
