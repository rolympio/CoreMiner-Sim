/**
 * Adaptadores das 5 funções planejadas para Excel (Custom Functions / Task Pane):
 * - CoreMiner.InspectDataset
 * - CoreMiner.P80
 * - CoreMiner.MassBalance
 * - CoreMiner.Hydrocyclone
 * - CoreMiner.Simulate
 *
 * REGRA CIENTÍFICA INEGOCIÁVEL:
 * Nenhuma equação matemática ou interpolação é implementada neste arquivo.
 * Todas as 5 funções delegam 100% dos cálculos ao backend oficial CoreMiner-Sim
 * via POST /mcp (solver Wegstein, SizeGrid, PlittCyclone e importers.py).
 */

import {
  callCoreMinerMcpTool,
  type CoreMinerClientConfig,
} from '../taskpane-client.ts';
import { matrixToCsvBase64 } from './formatters.ts';
import type {
  DistributionKind,
  ImportedPsdDataset,
  InspectDatasetToolResult,
  ProjectSpec,
  RunSimulationToolResult,
  SizeUnit,
  ValidateDatasetToolResult,
} from './types.ts';

export interface PlannedCustomFunctionSpec {
  excelName: string;
  backendTool: string;
  status: 'implemented_adapter_backed_by_official_api';
  descriptionPtBr: string;
  requiresExcelCustomFunctionsRuntime: boolean;
}

export const PLANNED_CUSTOM_FUNCTIONS: readonly PlannedCustomFunctionSpec[] = [
  {
    excelName: 'COREMINER.INSPECTDATASET',
    backendTool: 'MCP inspect_dataset',
    status: 'implemented_adapter_backed_by_official_api',
    descriptionPtBr:
      'Inspeciona intervalo/planilha enviada como CSV/XLSX em Base64, identifica colunas/unidades e alerta prompt injection.',
    requiresExcelCustomFunctionsRuntime: true,
  },
  {
    excelName: 'COREMINER.P80',
    backendTool: 'MCP validate_dataset + import_dataset',
    status: 'implemented_adapter_backed_by_official_api',
    descriptionPtBr:
      'Valida a curva granulométrica e retorna o P80 (µm) calculado exclusivamente pelo núcleo SizeGrid do CoreMiner-Sim.',
    requiresExcelCustomFunctionsRuntime: true,
  },
  {
    excelName: 'COREMINER.MASSBALANCE',
    backendTool: 'MCP run_simulation (core.mixer + core.splitter)',
    status: 'implemented_adapter_backed_by_official_api',
    descriptionPtBr:
      'Executa balanço de massa e água em regime permanente no solver oficial do CoreMiner-Sim.',
    requiresExcelCustomFunctionsRuntime: true,
  },
  {
    excelName: 'COREMINER.HYDROCYCLONE',
    backendTool: 'MCP get_model_parameters + run_simulation (grinding.plitt_cyclone)',
    status: 'implemented_adapter_backed_by_official_api',
    descriptionPtBr:
      'Simula hidrociclone pelo modelo oficial de Plitt (grinding.plitt_cyclone) com alertas hidráulicos.',
    requiresExcelCustomFunctionsRuntime: true,
  },
  {
    excelName: 'COREMINER.SIMULATE',
    backendTool: 'MCP run_simulation',
    status: 'implemented_adapter_backed_by_official_api',
    descriptionPtBr:
      'Executa um projeto CoreMiner completo (ProjectSpec JSON) no solver oficial Wegstein.',
    requiresExcelCustomFunctionsRuntime: true,
  },
] as const;

/** CoreMiner.InspectDataset — inspeciona matriz 2D ou arquivo Base64 via MCP oficial. */
export async function coreMinerInspectDataset(
  config: CoreMinerClientConfig,
  input:
    | { values: unknown[][]; filename?: string }
    | { fileBase64: string; filename: string; sheet?: string },
): Promise<InspectDatasetToolResult> {
  if ('values' in input) {
    const file_base64 = matrixToCsvBase64(input.values);
    return callCoreMinerMcpTool<InspectDatasetToolResult>(config, 'inspect_dataset', {
      filename: input.filename ?? 'selecao_excel.csv',
      file_base64,
    });
  }
  const args: Record<string, unknown> = {
    filename: input.filename,
    file_base64: input.fileBase64,
  };
  if (input.sheet) {
    args.sheet = input.sheet;
  }
  return callCoreMinerMcpTool<InspectDatasetToolResult>(config, 'inspect_dataset', args);
}

/** Valida curva granulométrica diretamente no backend (sem cálculos em JS). */
export async function coreMinerValidatePsd(
  config: CoreMinerClientConfig,
  aperturesUm: number[],
  passingPercent: number[],
  location = 'SelecaoExcel',
): Promise<ValidateDatasetToolResult> {
  return callCoreMinerMcpTool<ValidateDatasetToolResult>(config, 'validate_dataset', {
    apertures_um: aperturesUm,
    passing_percent: passingPercent,
    location,
  });
}

/**
 * CoreMiner.P80 — delega a importação e o cálculo do P80 (µm) ao importador oficial
 * (`import_dataset` -> `SizeGrid.p80`). Não faz nenhuma interpolação em JavaScript.
 */
export async function coreMinerP80(
  config: CoreMinerClientConfig,
  params: {
    fileBase64: string;
    filename: string;
    sheet?: string;
    sizeCol: number;
    valueCol: number;
    firstDataRow: number;
    lastDataRow?: number | null;
    sizeUnit: SizeUnit;
    distributionKind: DistributionKind;
    totalSolidsTph?: number | null;
    waterTph?: number;
    targetAperturesUm?: number[];
  },
): Promise<ImportedPsdDataset> {
  const args: Record<string, unknown> = {
    filename: params.filename,
    file_base64: params.fileBase64,
    size_col: params.sizeCol,
    value_col: params.valueCol,
    first_data_row: params.firstDataRow,
    size_unit: params.sizeUnit,
    distribution_kind: params.distributionKind,
    water_tph: params.waterTph ?? 0,
  };
  if (params.sheet) {
    args.sheet = params.sheet;
  }
  if (params.lastDataRow !== undefined && params.lastDataRow !== null) {
    args.last_data_row = params.lastDataRow;
  }
  if (params.totalSolidsTph !== undefined && params.totalSolidsTph !== null) {
    args.total_solids_tph = params.totalSolidsTph;
  }
  if (params.targetAperturesUm && params.targetAperturesUm.length > 0) {
    args.target_apertures_um = params.targetAperturesUm;
  }
  return callCoreMinerMcpTool<ImportedPsdDataset>(config, 'import_dataset', args);
}

/**
 * CoreMiner.MassBalance — executa balanço de massa e água no solver oficial
 * utilizando `core.mixer` + `core.splitter`.
 */
export async function coreMinerMassBalance(
  config: CoreMinerClientConfig,
  params: {
    aperturesUm: number[];
    solidsByClassTph: number[];
    waterTph: number;
    fractionToFirst: number;
    oreDensityTM3?: number;
    name?: string;
  },
): Promise<RunSimulationToolResult> {
  const project: ProjectSpec = {
    format_version: 1,
    name: params.name ?? 'Excel CoreMiner.MassBalance',
    apertures_um: params.aperturesUm,
    species: [{ id: 'minerio', density_t_m3: params.oreDensityTM3 ?? 3.2 }],
    units: [
      { id: 'misturador', type: 'core.mixer', params: { n_inputs: 2 } },
      {
        id: 'divisor',
        type: 'core.splitter',
        params: { fraction_to_first: params.fractionToFirst },
      },
    ],
    connections: [
      {
        source: { unit: 'misturador', port: 'product' },
        target: { unit: 'divisor', port: 'feed' },
      },
    ],
    feeds: [
      {
        target: { unit: 'misturador', port: 'first' },
        solids_tph: params.solidsByClassTph.map((v) => [v]),
        water_tph: params.waterTph,
      },
      {
        target: { unit: 'misturador', port: 'second' },
        solids_tph: params.solidsByClassTph.map(() => [0]),
        water_tph: 0,
      },
    ],
  };
  return coreMinerSimulate(config, project);
}

/**
 * CoreMiner.Hydrocyclone — simula hidrociclone Plitt oficial (`grinding.plitt_cyclone`)
 * buscando os parâmetros demonstrativos do próprio backend quando não informados.
 */
export async function coreMinerHydrocyclone(
  config: CoreMinerClientConfig,
  params: {
    aperturesUm: number[];
    solidsByClassTph: number[];
    waterTph: number;
    oreDensityTM3?: number;
    cycloneParamsOverride?: Record<string, unknown>;
    name?: string;
  },
): Promise<RunSimulationToolResult> {
  const nClasses = params.aperturesUm.length + 1;
  const meta = await callCoreMinerMcpTool<{ example_params: Record<string, unknown> }>(
    config,
    'get_model_parameters',
    { type_id: 'grinding.plitt_cyclone', n_classes: nClasses },
  );
  const cycloneParams = {
    ...meta.example_params,
    ...(params.cycloneParamsOverride ?? {}),
  };
  const project: ProjectSpec = {
    format_version: 1,
    name: params.name ?? 'Excel CoreMiner.Hydrocyclone',
    apertures_um: params.aperturesUm,
    species: [{ id: 'minerio', density_t_m3: params.oreDensityTM3 ?? 3.2 }],
    units: [{ id: 'ciclone', type: 'grinding.plitt_cyclone', params: cycloneParams }],
    connections: [],
    feeds: [
      {
        target: { unit: 'ciclone', port: 'feed' },
        solids_tph: params.solidsByClassTph.map((v) => [v]),
        water_tph: params.waterTph,
      },
    ],
  };
  return coreMinerSimulate(config, project);
}

/** CoreMiner.Simulate — executa qualquer ProjectSpec no solver oficial Wegstein. */
export async function coreMinerSimulate(
  config: CoreMinerClientConfig,
  project: ProjectSpec,
): Promise<RunSimulationToolResult> {
  return callCoreMinerMcpTool<RunSimulationToolResult>(config, 'run_simulation', { project });
}
