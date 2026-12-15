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
  warnings?: string[];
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

/** Mensagem legível de um erro 400 (núcleo) ou 422 (validação) da API. */
export function problem(body: unknown): { message: string; unit?: string } {
  const error = body as { message?: string; unit?: string | null; detail?: unknown };
  if (error.message) {
    return { message: error.message, ...(error.unit ? { unit: error.unit } : {}) };
  }
  return { message: `Dados inválidos: ${JSON.stringify(error.detail ?? body).slice(0, 300)}` };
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

function isValidGrid(apertures: number[]): boolean {
  return (
    apertures.length >= 2 &&
    apertures.every((v) => Number.isFinite(v) && v > 0) &&
    apertures.every((v, i) => i === 0 || v < (apertures[i - 1] ?? 0))
  );
}

function sameNumbers(a: number[], b: number[]): boolean {
  return a.length === b.length && a.every((v, i) => v === b[i]);
}

/** Mapeia cada índice de espécie nova para o índice anterior (-1 se for espécie nova). */
function speciesMapping(prevIds: string[], nextIds: string[]): number[] {
  const used = new Set<number>();
  const map = nextIds.map((id) => {
    const oldIndex = prevIds.indexOf(id);
    if (oldIndex !== -1 && !used.has(oldIndex)) {
      used.add(oldIndex);
      return oldIndex;
    }
    return -1;
  });
  if (prevIds.length === nextIds.length) {
    return map.map((mapped, i) => (mapped === -1 && !used.has(i) ? i : mapped));
  }
  return map;
}

/** Redistribui massas por classe entre malhas de peneiras preservando a soma total. */
function redistributeColumn(
  oldApertures: number[],
  newApertures: number[],
  oldMasses: number[],
): number[] {
  const newClasses = newApertures.length + 1;
  const total = oldMasses.reduce((acc, v) => acc + Math.max(0, v), 0);
  if (total <= 0) return Array.from({ length: newClasses }, () => 0);

  // Passante acumulada em cada abertura antiga (do grosso para o fino).
  const oldPassing = new Array<number>(oldApertures.length).fill(0);
  let below = Math.max(0, oldMasses[oldApertures.length] ?? 0);
  for (let k = oldApertures.length - 1; k >= 0; k -= 1) {
    oldPassing[k] = Math.min(1, Math.max(0, below / total));
    below += Math.max(0, oldMasses[k] ?? 0);
  }

  const coarsest = oldApertures[0] ?? 1;
  const finest = oldApertures[oldApertures.length - 1] ?? 1;
  const secondFinest = oldApertures[oldApertures.length - 2] ?? finest * 2;
  const virtualBottom = (finest * finest) / secondFinest;

  const evalPassing = (aperture: number): number => {
    if (aperture > coarsest) return 1;
    if (aperture === coarsest) return oldPassing[0] ?? 1;
    if (aperture === finest) return oldPassing[oldApertures.length - 1] ?? 0;
    if (aperture < finest) {
      if (aperture <= virtualBottom || finest <= virtualBottom) return 0;
      const t = Math.log(aperture / virtualBottom) / Math.log(finest / virtualBottom);
      return t * (oldPassing[oldApertures.length - 1] ?? 0);
    }
    for (let k = 0; k < oldApertures.length - 1; k += 1) {
      const high = oldApertures[k] ?? coarsest;
      const low = oldApertures[k + 1] ?? finest;
      if (aperture <= high && aperture >= low) {
        if (aperture === low) return oldPassing[k + 1] ?? 0;
        const t = Math.log(aperture / low) / Math.log(high / low);
        return (oldPassing[k + 1] ?? 0) + t * ((oldPassing[k] ?? 1) - (oldPassing[k + 1] ?? 0));
      }
    }
    return 0;
  };

  const newPassing: number[] = [];
  let upper = 1;
  for (const aperture of newApertures) {
    const clamped = Math.min(upper, Math.max(0, evalPassing(aperture)));
    newPassing.push(clamped);
    upper = clamped;
  }

  const fractions: number[] = [];
  let prev = 1;
  for (const p of newPassing) {
    fractions.push(Math.max(0, prev - p));
    prev = p;
  }
  fractions.push(Math.max(0, prev));
  return fractions.map((f) => Number((f * total).toFixed(10)));
}

function defaultBallMillMatrices(nClasses: number) {
  const breakage = Array.from({ length: nClasses }, () =>
    Array.from({ length: nClasses }, () => 0),
  );
  for (let j = 0; j < nClasses - 2; j += 1) {
    const nextRow = breakage[j + 1];
    const bottomRow = breakage[nClasses - 1];
    if (nextRow) nextRow[j] = 0.7;
    if (bottomRow) bottomRow[j] = 0.3;
  }
  const lastRow = breakage[nClasses - 1];
  if (lastRow && nClasses >= 2) lastRow[nClasses - 2] = 1;
  const selection = Array.from({ length: nClasses }, (_, i) => {
    if (i === nClasses - 1) return 0;
    if (nClasses <= 2) return 2;
    return Number((2 - (1.3 * i) / (nClasses - 2)).toFixed(3));
  });
  return { selection_per_h: selection, breakage };
}

/**
 * Adapta alimentações, parâmetros por espécie/classe e medições quando a malha ou
 * as espécies do projeto mudam, evitando erros de dimensão na simulação.
 */
export function adaptNodesToSettings(
  prev: Settings,
  next: Settings,
  nodes: UnitNode[],
): { nodes: UnitNode[]; notice: string } {
  const prevIds = prev.species.map((s) => s.id);
  const nextIds = next.species.map((s) => s.id);
  const speciesChanged =
    prevIds.length !== nextIds.length || prevIds.some((id, i) => id !== nextIds[i]);
  const gridChanged =
    isValidGrid(prev.apertures_um) &&
    isValidGrid(next.apertures_um) &&
    !sameNumbers(prev.apertures_um, next.apertures_um);

  if (!speciesChanged && !gridChanged) return { nodes, notice: '' };

  const map = speciesMapping(prevIds, nextIds);
  const newClasses = next.apertures_um.length + 1;
  const oldClasses = prev.apertures_um.length + 1;
  const resizedMills: string[] = [];
  const clearedMeasurements: string[] = [];

  const updated = nodes.map((node) => {
    let params = node.data.params;
    let feeds = node.data.feeds;
    let measured = node.data.measured;

    if (Object.keys(feeds).length > 0) {
      feeds = Object.fromEntries(
        Object.entries(feeds).map(([port, feed]) => {
          let rows = feed.solids_tph;
          if (speciesChanged) {
            rows = rows.map((row) => map.map((oldIdx) => (oldIdx >= 0 ? (row[oldIdx] ?? 0) : 0)));
          }
          if (gridChanged) {
            const cols = nextIds.map((_, colIdx) =>
              redistributeColumn(
                prev.apertures_um,
                next.apertures_um,
                rows.map((row) => row[colIdx] ?? 0),
              ),
            );
            rows = Array.from({ length: newClasses }, (_, r) =>
              nextIds.map((_, c) => cols[c]?.[r] ?? 0),
            );
          }
          return [port, { ...feed, solids_tph: rows }];
        }),
      );
    }

    if (speciesChanged) {
      const nextParams = { ...params };
      if (Array.isArray(nextParams['recovery_to_concentrate'])) {
        const list = nextParams['recovery_to_concentrate'] as number[];
        nextParams['recovery_to_concentrate'] = map.map((oldIdx) =>
          oldIdx >= 0 ? (list[oldIdx] ?? 0.5) : 0.5,
        );
      }
      if (Array.isArray(nextParams['rate_per_min'])) {
        const list = nextParams['rate_per_min'] as number[];
        nextParams['rate_per_min'] = map.map((oldIdx) => (oldIdx >= 0 ? (list[oldIdx] ?? 0) : 0));
      }
      if (Array.isArray(nextParams['recovery'])) {
        const matrix = nextParams['recovery'] as number[][];
        const colCount = matrix[0]?.length ?? 1;
        if (colCount !== 1 && matrix.length > 0) {
          const share = Number((1 / matrix.length).toFixed(6));
          nextParams['recovery'] = matrix.map((row, rowIdx) =>
            map.map((oldIdx) => {
              if (oldIdx >= 0) return row[oldIdx] ?? 0;
              return rowIdx === matrix.length - 1
                ? Number((1 - share * (matrix.length - 1)).toFixed(6))
                : share;
            }),
          );
        }
      }
      params = nextParams;
    }

    if (gridChanged) {
      if (
        node.data.type === 'grinding.ball_mill_pbm' &&
        oldClasses !== newClasses &&
        Array.isArray(params['selection_per_h'])
      ) {
        params = { ...params, ...defaultBallMillMatrices(newClasses) };
        resizedMills.push(node.id);
      }
      if (measured && Object.keys(measured).length > 0) {
        measured = {};
        clearedMeasurements.push(node.id);
      }
    }

    return { ...node, data: { ...node.data, params, feeds, ...(measured ? { measured } : {}) } };
  });

  const parts: string[] = [];
  if (speciesChanged) {
    parts.push('Espécies atualizadas: alimentações e vetores por espécie foram ajustados.');
  }
  if (gridChanged) {
    parts.push('Malha alterada: alimentações redistribuídas preservando a tonelagem total.');
  }
  if (resizedMills.length > 0) {
    parts.push(
      `Parâmetros do moinho reajustados para ${String(newClasses)} classes (revise antes de simular): ${resizedMills.join(', ')}.`,
    );
  }
  if (clearedMeasurements.length > 0) {
    parts.push('Medições anteriores foram limpas por incompatibilidade com a nova malha.');
  }
  return { nodes: updated, notice: parts.join(' ') };
}

/**
 * Calcula a carga circulante (%) de classificadores em circuito fechado:
 * razão entre a vazão de sólidos retornados (saídas de reciclo) e a vazão de
 * sólidos da saída principal (overflow/undersize/product).
 */
export function circulatingLoads(result: SimulationResult): { unit: string; percent: number }[] {
  if (result.iterations <= 0) return [];
  const byUnit = new Map<string, StreamResult[]>();
  for (const s of result.streams) {
    const list = byUnit.get(s.source.unit) ?? [];
    list.push(s);
    byUnit.set(s.source.unit, list);
  }
  const found: { unit: string; percent: number }[] = [];
  for (const [unit, list] of byUnit) {
    const byPort = Object.fromEntries(list.map((s) => [s.source.port, s]));
    const under = byPort['underflow'];
    const over = byPort['overflow'];
    if (under && over && !under.is_product && over.solids_tph > 0) {
      found.push({ unit, percent: (100 * under.solids_tph) / over.solids_tph });
      continue;
    }
    const product = byPort['product'];
    const oversize = byPort['oversize'];
    const undersize = byPort['undersize'];
    if (product && oversize && undersize && product.solids_tph > 0) {
      const returned =
        (!oversize.is_product ? oversize.solids_tph : 0) +
        (!undersize.is_product ? undersize.solids_tph : 0);
      if (returned > 0) {
        found.push({ unit, percent: (100 * returned) / product.solids_tph });
      }
      continue;
    }
    if (oversize && undersize && !oversize.is_product && undersize.solids_tph > 0) {
      found.push({ unit, percent: (100 * oversize.solids_tph) / undersize.solids_tph });
    }
  }
  return found;
}
