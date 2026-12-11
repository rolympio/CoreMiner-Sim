import type { Edge, Node } from '@xyflow/react';
import type { components } from './api/schema';

type Schemas = components['schemas'];
export type Project = Schemas['Project'];
export type EquipmentType = Schemas['EquipmentType'];
export type UserModels = Schemas['UserModels'];
export type SimulationResult = Schemas['SimulationResult'];
export type StreamResult = Schemas['StreamResult'];
export type Feed = Pick<Schemas['FeedSpec'], 'solids_tph' | 'water_tph'>;

export type Appearance = NonNullable<Schemas['UnitSpec']['appearance']>;
export type UnitData = {
  type: string;
  params: Record<string, unknown>;
  feeds: Record<string, Feed>;
  measured?: Record<string, number[]>;
  spec?: EquipmentType;
  failed?: boolean;
  appearance?: Appearance;
  /** Versão do modelo com que o projeto foi salvo. */
  model_version?: string;
  /** Modelo do usuário: arquivo com que o projeto foi montado. */
  sha256?: string;
};
export type UnitNode = Node<UnitData, 'unit'>;
export type Settings = Pick<Project, 'name' | 'apertures_um' | 'species'>;

export function toFlow(project: Project, types: EquipmentType[]) {
  const nodes: UnitNode[] = project.units.map((unit) => {
    const spec = types.find((t) => t.type === unit.type);
    return {
      id: unit.id,
      type: 'unit',
      position: { x: unit.position.x, y: unit.position.y },
      data: {
        type: unit.type,
        params: unit.params,
        feeds: Object.fromEntries(
          project.feeds
            .filter((f) => f.target.unit === unit.id)
            .map((f) => [f.target.port, { solids_tph: f.solids_tph, water_tph: f.water_tph }]),
        ),
        measured: Object.fromEntries(
          project.measurements
            .filter((m) => m.source.unit === unit.id)
            .map((m) => [m.source.port, m.passing_percent]),
        ),
        ...(spec ? { spec } : {}),
        appearance: unit.appearance,
        ...(unit.model_version ? { model_version: unit.model_version } : {}),
        ...(unit.model_sha256 ? { sha256: unit.model_sha256 } : {}),
      },
    };
  });
  const edges: Edge[] = project.connections.map(({ source, target }) =>
    edgeBetween(source.unit, source.port, target.unit, target.port),
  );
  return { nodes, edges };
}

export function edgeBetween(
  source: string,
  sourceHandle: string,
  target: string,
  targetHandle: string,
): Edge {
  const id = `${source}.${sourceHandle}->${target}.${targetHandle}`;
  return { id, source, sourceHandle, target, targetHandle };
}

export function toProject(settings: Settings, nodes: UnitNode[], edges: Edge[]): Project {
  const connected = new Set(edges.map((e) => `${e.target}.${e.targetHandle ?? ''}`));
  return {
    format_version: 1,
    name: settings.name,
    apertures_um: settings.apertures_um,
    species: settings.species,
    units: nodes.map((n) => {
      const version = n.data.model_version ?? n.data.spec?.version;
      return {
        id: n.id,
        type: n.data.type,
        params: n.data.params,
        position: { x: n.position.x, y: n.position.y },
        appearance: n.data.appearance ?? { icon: '', color: '', flipped: false },
        ...(version ? { model_version: version } : {}),
        // Só modelos do usuário levam o hash; os demais arquivos abrem em versões antigas.
        ...(n.data.type.startsWith('usuario.')
          ? { model_sha256: n.data.sha256 ?? n.data.spec?.sha256 ?? '' }
          : {}),
      };
    }),
    connections: edges.map((e) => ({
      source: { unit: e.source, port: e.sourceHandle ?? '' },
      target: { unit: e.target, port: e.targetHandle ?? '' },
    })),
    // Uma porta ligada ignora a alimentação guardada; ela volta se a ligação for removida.
    feeds: nodes.flatMap((n) =>
      Object.entries(n.data.feeds)
        .filter(([port]) => !connected.has(`${n.id}.${port}`))
        .map(([port, feed]) => ({ target: { unit: n.id, port }, ...feed })),
    ),
    measurements: nodes.flatMap((n) =>
      Object.entries(n.data.measured ?? {}).map(([port, passing_percent]) => ({
        source: { unit: n.id, port },
        passing_percent,
      })),
    ),
  };
}

export function nextId(type: string, nodes: UnitNode[]): string {
  const base = type.split('.').pop() ?? 'unit';
  let i = 1;
  while (nodes.some((n) => n.id === `${base}-${String(i)}`)) i += 1;
  return `${base}-${String(i)}`;
}

/** Aceita vírgula ou ponto decimal; números separados por espaço, tab ou ponto e vírgula. */
export function parseNumbers(text: string): number[] | null {
  const parts = text.split(/[\s;]+/).filter(Boolean);
  const values = parts.map((p) => Number(p.replace(',', '.')));
  return values.length > 0 && values.every(Number.isFinite) ? values : null;
}

export function parseMatrix(text: string): number[][] | null {
  const rows = text.split('\n').filter((line) => line.trim());
  const matrix = rows.map(parseNumbers);
  return matrix.length > 0 && matrix.every((row) => row !== null) ? matrix : null;
}

export const formatNumbers = (values: number[]) => values.join('  ');
export const formatMatrix = (matrix: number[][]) => matrix.map(formatNumbers).join('\n');

export const streamName = (s: StreamResult) => `${s.source.unit} · ${s.source.port}`;

export function format(value: number | null | undefined, digits = 2): string {
  return value === null || value === undefined
    ? '—'
    : value.toLocaleString('pt-BR', {
        minimumFractionDigits: digits,
        maximumFractionDigits: digits,
      });
}

/** Desvio RMS, em pontos percentuais, entre a granulometria medida e a simulada. */
export function rmsDeviation(measured: number[], simulated: number[]): number | null {
  if (measured.length === 0 || measured.length !== simulated.length) return null;
  const squares = measured.map((m, i) => (m - (simulated[i] ?? 0)) ** 2);
  return Math.sqrt(squares.reduce((a, b) => a + b, 0) / squares.length);
}

/** Troca o nome de um equipamento nos blocos e nas ligações; null se o nome não serve. */
export function renameUnit(nodes: UnitNode[], edges: Edge[], from: string, to: string) {
  if (!to || (to !== from && nodes.some((n) => n.id === to))) return null;
  return {
    nodes: nodes.map((n) => (n.id === from ? { ...n, id: to } : n)),
    edges: edges.map((e) => {
      const source = e.source === from ? to : e.source;
      const target = e.target === from ? to : e.target;
      return edgeBetween(source, e.sourceHandle ?? '', target, e.targetHandle ?? '');
    }),
  };
}

type PortRule = { port_side?: 'inputs' | 'outputs'; port_names?: string[]; default?: number };

/** Portas do bloco: fixas no tipo ou definidas por um parâmetro marcado com port_side. */
export function portsOf(data: Pick<UnitData, 'spec' | 'params'>) {
  const ports = { inputs: data.spec?.inputs ?? [], outputs: data.spec?.outputs ?? [] };
  const properties = (data.spec?.params_schema['properties'] ?? {}) as Record<string, PortRule>;
  for (const [name, rule] of Object.entries(properties)) {
    if (!rule.port_side) continue;
    const value = data.params[name] ?? rule.default;
    if (rule.port_names && typeof value === 'number') {
      ports[rule.port_side] = rule.port_names.slice(0, value);
    } else if (Array.isArray(value)) {
      ports[rule.port_side] = value.map(String);
    }
  }
  return ports;
}

/** Remove ligações presas a portas que deixaram de existir. */
export function pruneEdges(edges: Edge[], id: string, data: UnitData): Edge[] {
  const { inputs, outputs } = portsOf(data);
  return edges.filter(
    (e) =>
      (e.target !== id || inputs.includes(e.targetHandle ?? '')) &&
      (e.source !== id || outputs.includes(e.sourceHandle ?? '')),
  );
}
