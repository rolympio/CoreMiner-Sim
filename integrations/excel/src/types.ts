/**
 * Contratos tipados do suplemento Excel CoreMiner-Sim.
 * Espelham os esquemas oficiais do backend Python (FastAPI OpenAPI + MCP 2025-03-26).
 */

export type SizeUnit = 'um' | 'mm' | 'cm';

export type DistributionKind =
  | 'cumulative_passing_pct'
  | 'cumulative_retained_pct'
  | 'retained_pct'
  | 'solids_tph'
  | 'solids_kgh'
  | 'solids_tpd';

export interface ValidationIssue {
  severity: 'error' | 'warning';
  code: string;
  location: string;
  message: string;
}

export interface CellProvenance {
  field: string;
  source_file: string;
  sheet: string;
  cell: string;
  original_value: string;
  original_unit: string;
  converted_value: number;
  converted_unit: string;
  method: string;
  confidence: 'high' | 'medium' | 'low';
  classification: string;
}

export interface DatasetInspection {
  source_file: string;
  file_format: 'xlsx' | 'csv' | 'tsv';
  sheets: string[];
  selected_sheet: string;
  row_count_scanned: number;
  col_count_scanned: number;
  suggested_header_row: number | null;
  suggested_size_col: number | null;
  suggested_size_unit: SizeUnit | null;
  suggested_value_col: number | null;
  suggested_kind: DistributionKind | null;
  preview_rows: string[][];
  security_warnings: ValidationIssue[];
}

export interface InspectDatasetToolResult {
  untrusted_data_notice: string;
  inspection: DatasetInspection;
}

export interface ImportedPsdDataset {
  source_file: string;
  sheet: string;
  distribution_kind: DistributionKind;
  size_unit: SizeUnit;
  source_apertures_um: number[];
  source_passing_percent: number[];
  target_apertures_um: number[];
  solids_by_class_tph: number[];
  total_solids_tph: number;
  water_tph: number;
  solids_percent: number | null;
  p80_um: number | null;
  provenance: CellProvenance[];
  issues: ValidationIssue[];
  needs_human_confirmation: boolean;
  untrusted_data_notice?: string;
}

export interface ValidateDatasetToolResult {
  valid: boolean;
  issues: ValidationIssue[];
}

export interface PortRef {
  unit: string;
  port: string;
}

export interface SpeciesSpec {
  id: string;
  density_t_m3: number;
  fe_percent?: number | null;
  sio2_percent?: number | null;
}

export interface UnitSpec {
  id: string;
  type: string;
  params: Record<string, unknown>;
}

export interface ConnectionSpec {
  source: PortRef;
  target: PortRef;
}

export interface FeedSpec {
  target: PortRef;
  solids_tph: number[][];
  water_tph: number;
}

export interface ProjectSpec {
  format_version: 1;
  name: string;
  apertures_um: number[];
  species: SpeciesSpec[];
  units: UnitSpec[];
  connections: ConnectionSpec[];
  feeds: FeedSpec[];
  measurements?: Array<{ source: PortRef; passing_percent: number[] }>;
}

export interface StreamResult {
  source: PortRef;
  is_product: boolean;
  solids_tph: number;
  water_tph: number;
  solids_percent: number | null;
  pulp_density_t_m3: number | null;
  p80_um: number | null;
  passing_percent: number[] | null;
  solids_by_species_tph: number[];
  fe_percent?: number | null;
  sio2_percent?: number | null;
  fe_recovery_percent?: number | null;
}

export interface SimulationResult {
  streams: StreamResult[];
  feeds: StreamResult[];
  iterations: number;
  residual_history: number[];
  global_residual_tph: number;
  unit_residual_tph: Record<string, number>;
  warnings: string[];
  unit_indicators: Record<string, Record<string, number>>;
  example_units: string[];
}

export interface RunSimulationToolResult {
  elapsed_ms: number;
  coreminer_version: string;
  validation_notice: string;
  result: SimulationResult;
}

export interface HealthCheckResult {
  status: string;
  version: string;
  mcpProtocolVersion: string;
  mcpServerName: string;
  mcpToolsCount: number;
}

export interface WorksheetRangeSnapshot {
  sheetName: string;
  address: string;
  rowCount: number;
  columnCount: number;
  values: unknown[][];
}

export interface MappingFormState {
  sizeCol: number;
  valueCol: number;
  firstDataRow: number;
  lastDataRow: number | null;
  sizeUnit: SizeUnit;
  distributionKind: DistributionKind;
  totalSolidsTph: number | null;
  waterTph: number;
  humanConfirmed: boolean;
}

export interface TraceableRunRecord {
  timestampIso: string;
  apiBaseUrl: string;
  sourceSheet: string;
  sourceAddress: string;
  operation: string;
  coreminerVersion: string;
  validationNotice: string;
  elapsedMs: number;
  simulation?: SimulationResult;
  imported?: ImportedPsdDataset;
  securityWarnings: ValidationIssue[];
}
