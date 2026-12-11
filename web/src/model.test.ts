import { describe, expect, test } from 'vitest';
import {
  edgeBetween,
  format,
  nextId,
  parseMatrix,
  parseNumbers,
  portsOf,
  pruneEdges,
  renameUnit,
  rmsDeviation,
  type Project,
  toFlow,
  toProject,
} from './model';
import { logTicks } from './scale';

const look = { icon: '', color: '', flipped: false };
const project: Project = {
  format_version: 1,
  name: 'p',
  apertures_um: [200, 100],
  species: [{ id: 'ore', density_t_m3: 3 }],
  units: [
    { id: 'a', type: 'core.mixer', params: {}, position: { x: 1, y: 2 }, appearance: look },
    {
      id: 'b',
      type: 'core.splitter',
      params: { fraction_to_first: 0.5 },
      position: { x: 3, y: 4 },
      appearance: look,
    },
  ],
  connections: [{ source: { unit: 'a', port: 'product' }, target: { unit: 'b', port: 'feed' } }],
  feeds: [{ target: { unit: 'a', port: 'first' }, solids_tph: [[1], [2], [3]], water_tph: 4 }],
  measurements: [{ source: { unit: 'b', port: 'first' }, passing_percent: [80, 40] }],
};

describe('projeto', () => {
  test('ida e volta pelo editor preserva o arquivo', () => {
    const { nodes, edges } = toFlow(project, []);
    expect(toProject(project, nodes, edges)).toEqual(project);
  });

  test('porta ligada não envia a alimentação guardada', () => {
    const { nodes, edges } = toFlow(project, []);
    const all = [...edges, edgeBetween('b', 'first', 'a', 'first')];
    expect(toProject(project, nodes, all).feeds).toEqual([]);
  });

  test('gera identificador livre', () => {
    const { nodes } = toFlow(project, []);
    expect(nextId('core.mixer', nodes)).toBe('mixer-1');
  });
});

describe('números e eixos', () => {
  test('aceita vírgula decimal e recusa texto', () => {
    expect(parseNumbers('1,5; 2  3.25')).toEqual([1.5, 2, 3.25]);
    expect(parseNumbers('1 x')).toBeNull();
    expect(parseNumbers('')).toBeNull();
    expect(parseMatrix('1 2\n3 4\n')).toEqual([
      [1, 2],
      [3, 4],
    ]);
    expect(parseMatrix('1\nx')).toBeNull();
  });

  test('formata em pt-BR e mostra traço quando não há valor', () => {
    expect(format(1234.5, 1)).toBe('1.234,5');
    expect(format(null)).toBe('—');
  });

  test('marcas do eixo logarítmico', () => {
    expect(logTicks(63, 1000)).toEqual([100, 200, 500, 1000]);
  });
});

test('desvio RMS entre medido e simulado', () => {
  expect(rmsDeviation([80, 40], [83, 36])).toBeCloseTo(Math.sqrt(12.5));
  expect(rmsDeviation([], [])).toBeNull();
  expect(rmsDeviation([1], [1, 2])).toBeNull();
});

test('renomear atualiza as ligações e recusa nome repetido', () => {
  const { nodes, edges } = toFlow(project, []);
  const renamed = renameUnit(nodes, edges, 'a', 'caixa');
  expect(renamed?.edges[0]?.source).toBe('caixa');
  expect(renameUnit(nodes, edges, 'a', 'b')).toBeNull();
  expect(renameUnit(nodes, edges, 'a', '')).toBeNull();
});

test('portas seguem o parâmetro e ligações órfãs são removidas', () => {
  const spec = {
    type: 'core.mixer',
    version: '1',
    name: 'M',
    inputs: ['first', 'second'],
    outputs: ['product'],
    params_schema: {
      properties: {
        n_inputs: { port_side: 'inputs', port_names: ['first', 'second', 'input_3'], default: 2 },
      },
    },
  };
  const data = { type: 'core.mixer', params: { n_inputs: 3 }, feeds: {}, spec };
  expect(portsOf(data).inputs).toEqual(['first', 'second', 'input_3']);
  const edges = [edgeBetween('a', 'product', 'm', 'input_3')];
  expect(pruneEdges(edges, 'm', data)).toHaveLength(1);
  expect(pruneEdges(edges, 'm', { ...data, params: {} })).toHaveLength(0);
});

test('guarda a impressão digital só dos modelos do usuário', () => {
  const base = { feeds: {}, params: {} };
  const nodes = [
    {
      id: 'm',
      type: 'unit' as const,
      position: { x: 0, y: 0 },
      data: { ...base, type: 'usuario.meu', sha256: 'abc' },
    },
    {
      id: 'c',
      type: 'unit' as const,
      position: { x: 0, y: 0 },
      data: { ...base, type: 'core.mixer' },
    },
  ];
  const project = toProject({ name: 'p', apertures_um: [2, 1], species: [] }, nodes, []);
  expect(project.units[0]?.model_sha256).toBe('abc');
  expect(project.units[1]).not.toHaveProperty('model_sha256');
  expect(toFlow({ ...project, measurements: [] }, []).nodes[0]?.data.sha256).toBe('abc');
});

test('guarda e restaura model_version ao serializar o projeto', () => {
  const spec = {
    type: 'grinding.plitt_cyclone',
    version: '2',
    name: 'Plitt',
    inputs: ['feed'],
    outputs: ['overflow', 'underflow'],
    params_schema: {},
  };
  const nodes = [
    {
      id: 'c',
      type: 'unit' as const,
      position: { x: 0, y: 0 },
      data: { type: 'grinding.plitt_cyclone', params: {}, feeds: {}, spec },
    },
  ];
  const saved = toProject({ name: 'p', apertures_um: [2, 1], species: [] }, nodes, []);
  expect(saved.units[0]?.model_version).toBe('2');
  const restored = toFlow({ ...saved, measurements: [] }, []);
  expect(restored.nodes[0]?.data.model_version).toBe('2');
});
