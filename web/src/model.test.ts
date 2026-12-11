import { describe, expect, test } from 'vitest';
import {
  adaptNodesToSettings,
  circulatingLoads,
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

describe('redimensionamento ao alterar espécies ou malha', () => {
  const baseSettings = {
    name: 'Usina',
    apertures_um: [500, 250, 125],
    species: [
      { id: 'hematita', density_t_m3: 5.26 },
      { id: 'quartzo', density_t_m3: 2.65 },
    ],
  };

  const makeNodes = () => [
    {
      id: 'moinho',
      type: 'unit' as const,
      position: { x: 0, y: 0 },
      data: {
        type: 'grinding.ball_mill_pbm',
        params: {
          selection_per_h: [2, 1.5, 1, 0],
          breakage: [
            [0, 0, 0, 0],
            [0.7, 0, 0, 0],
            [0, 0.7, 0, 0],
            [0.3, 0.3, 1, 0],
          ],
          residence_h: 0.5,
        },
        feeds: {
          feed: {
            solids_tph: [
              [20, 10],
              [30, 15],
              [25, 12],
              [15, 8],
            ],
            water_tph: 50,
          },
        },
        measured: { product: [95, 70, 35] },
      },
    },
    {
      id: 'sep',
      type: 'unit' as const,
      position: { x: 100, y: 0 },
      data: {
        type: 'beneficiation.species_split',
        params: { recovery_to_concentrate: [0.92, 0.08], water_to_concentrate: 0.3 },
        feeds: {},
      },
    },
    {
      id: 'flot',
      type: 'unit' as const,
      position: { x: 200, y: 0 },
      data: {
        type: 'concentration.flotation',
        params: { rate_per_min: [0.01, 0.25], cells: 4 },
        feeds: {},
      },
    },
    {
      id: 'custom',
      type: 'unit' as const,
      position: { x: 300, y: 0 },
      data: {
        type: 'custom.separator',
        params: {
          output_names: ['a', 'b'],
          recovery: [
            [0.8, 0.2],
            [0.2, 0.8],
          ],
          water: [0.5, 0.5],
        },
        feeds: {},
      },
    },
  ];

  test('adicionar e remover espécies preserva colunas existentes e ajusta vetores', () => {
    const nodes = makeNodes();
    const added = adaptNodesToSettings(
      baseSettings,
      {
        ...baseSettings,
        species: [...baseSettings.species, { id: 'magnetita', density_t_m3: 5.15 }],
      },
      nodes,
    );
    expect(added.notice).toContain('Espécies atualizadas');
    expect(added.nodes[0]?.data.feeds['feed']?.solids_tph[0]).toEqual([20, 10, 0]);
    expect(added.nodes[1]?.data.params['recovery_to_concentrate']).toEqual([0.92, 0.08, 0.5]);
    expect(added.nodes[2]?.data.params['rate_per_min']).toEqual([0.01, 0.25, 0]);
    const customRec = added.nodes[3]?.data.params['recovery'] as number[][];
    expect(customRec[0]).toEqual([0.8, 0.2, 0.5]);
    expect(customRec[1]).toEqual([0.2, 0.8, 0.5]);

    const removed = adaptNodesToSettings(
      {
        ...baseSettings,
        species: [...baseSettings.species, { id: 'magnetita', density_t_m3: 5.15 }],
      },
      { ...baseSettings, species: [{ id: 'quartzo', density_t_m3: 2.65 }] },
      added.nodes,
    );
    expect(removed.nodes[0]?.data.feeds['feed']?.solids_tph[0]).toEqual([10]);
    expect(removed.nodes[1]?.data.params['recovery_to_concentrate']).toEqual([0.08]);
  });

  test('alterar malha conserva tonelagem total por espécie e reajusta matrizes do moinho', () => {
    const nodes = makeNodes();
    const next = { ...baseSettings, apertures_um: [1000, 500, 300, 150, 63] };
    const { nodes: adapted, notice } = adaptNodesToSettings(baseSettings, next, nodes);

    const feed = adapted[0]?.data.feeds['feed'];
    expect(feed?.solids_tph).toHaveLength(6);
    const totalHem = feed?.solids_tph.reduce((acc, row) => acc + (row[0] ?? 0), 0);
    const totalQtz = feed?.solids_tph.reduce((acc, row) => acc + (row[1] ?? 0), 0);
    expect(totalHem).toBeCloseTo(90, 6);
    expect(totalQtz).toBeCloseTo(45, 6);

    const sel = adapted[0]?.data.params['selection_per_h'] as number[];
    const brk = adapted[0]?.data.params['breakage'] as number[][];
    expect(sel).toHaveLength(6);
    expect(sel[5]).toBe(0);
    expect(brk).toHaveLength(6);
    for (let j = 0; j < 5; j += 1) {
      const colSum = brk.reduce((acc, row) => acc + (row[j] ?? 0), 0);
      expect(colSum).toBeCloseTo(1, 10);
    }
    expect(adapted[0]?.data.measured).toEqual({});
    expect(notice).toContain('Malha alterada');
    expect(notice).toContain('moinho');
    expect(notice).toContain('Medições');
  });

  test('mudar apenas o nome do projeto não altera os blocos', () => {
    const nodes = makeNodes();
    const result = adaptNodesToSettings(baseSettings, { ...baseSettings, name: 'Novo' }, nodes);
    expect(result.nodes).toBe(nodes);
    expect(result.notice).toBe('');
  });
});

test('calcula carga circulante para moagem, pelotamento e ignora circuito aberto', () => {
  const s = (unit: string, port: string, solids_tph: number, is_product: boolean) => ({
    source: { unit, port },
    is_product,
    solids_tph,
    water_tph: 10,
    solids_percent: 50,
    pulp_density_t_m3: 1.5,
    p80_um: 100,
    passing_percent: [80, 40],
    solids_by_species_tph: [solids_tph],
  });
  const base = {
    feeds: [],
    residual_history: [1, 1e-8],
    global_residual_tph: 1e-8,
    unit_residual_tph: {},
    warnings: [],
    unit_indicators: {},
    example_units: [],
  };

  expect(
    circulatingLoads({
      ...base,
      iterations: 10,
      streams: [s('ciclone', 'underflow', 250, false), s('ciclone', 'overflow', 100, true)],
    }),
  ).toEqual([{ unit: 'ciclone', percent: 250 }]);

  expect(
    circulatingLoads({
      ...base,
      iterations: 4,
      streams: [
        s('peneira', 'oversize', 10, false),
        s('peneira', 'undersize', 20, false),
        s('peneira', 'product', 100, true),
      ],
    }),
  ).toEqual([{ unit: 'peneira', percent: 30 }]);

  expect(
    circulatingLoads({
      ...base,
      iterations: 0,
      streams: [s('ciclone', 'underflow', 250, false), s('ciclone', 'overflow', 100, true)],
    }),
  ).toEqual([]);
});
