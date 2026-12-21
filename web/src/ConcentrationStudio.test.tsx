import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import type { components } from './api/schema';
import { DesignStudio } from './DesignStudio';

type Response_ = components['schemas']['ConcentrationResponse'];
type Project = components['schemas']['Project'];

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const projectOf = (name: string): Project => ({
  format_version: 1,
  name,
  apertures_um: [1000, 500, 250, 125, 63],
  species: [
    { id: 'magnetita', density_t_m3: 5.2 },
    { id: 'ganga', density_t_m3: 2.65 },
  ],
  units: [],
  connections: [],
  feeds: [],
  measurements: [],
});

const metrics = (fe: number, rec: number, energy: number | null) => ({
  fe_grade_percent: fe,
  sio2_grade_percent: 4.2,
  fe_recovery_percent: rec,
  mass_recovery_percent: 40,
  p80_um: 44,
  comminution_energy_kwh_t: energy,
});

const ok: Response_ = {
  status: 'ok',
  alternatives: [
    {
      topology_id: 'mag>reg>mag',
      description: 'Magnética, remoagem e magnética de limpeza',
      project: projectOf('Alternativa 1'),
      metrics: metrics(67.5, 91.2, 18.4),
      design_variables: { campo: 0.12 },
      active_constraints: [],
      missing_data: [],
    },
    {
      topology_id: 'mag>spiral',
      description: 'Magnética e espiral',
      project: projectOf('Alternativa 2'),
      metrics: metrics(66.1, 93.7, 14.9),
      design_variables: {},
      active_constraints: [],
      missing_data: [],
    },
  ],
  rejected: [
    {
      topology_id: 'flot',
      description: 'Flotação simples',
      reason_code: 'grade_not_met',
      reason: 'Nenhum ponto atingiu o teor mínimo de Fe.',
    },
  ],
  pareto_ids: ['mag>spiral'],
  diagnosis: [],
  missing_data: ['Curvas de partição medidas dos separadores.'],
  experimental: ['Eficiência de separação magnética (hipótese, origem D).'],
  search: { method: 'differential_evolution' },
  stopped_by: null,
  memory: { status: 'ok' },
};

/** Responde ao POST da síntese e guarda corpos e caminhos. */
function serve(response: () => Response) {
  const calls: { path: string; body: unknown }[] = [];
  vi.stubGlobal('fetch', async (request: Request) => {
    calls.push({ path: new URL(request.url).pathname, body: await request.clone().json() });
    return response();
  });
  return calls;
}

const run = () => {
  fireEvent.click(screen.getByRole('button', { name: 'Sintetizar circuitos' }));
};
const section = () => screen.getByRole('region', { name: 'Síntese de circuitos de concentração' });

test('renders_concentration_section_inside_design_tab', () => {
  render(<DesignStudio onOpen={vi.fn()} />);
  const box = within(section());
  expect(box.getByRole('heading', { name: 'Síntese de circuitos de concentração' })).toBeTruthy();
  expect(
    box.getByText(/Estimativa preliminar de engenharia; não validada com dados de planta\./),
  ).toBeTruthy();
  expect(box.getByText(/só a cominuição/)).toBeTruthy();
  expect(box.getByText(/comparativo/)).toBeTruthy();
  expect(box.getByText(/exatamente duas espécies/)).toBeTruthy();
  expect(box.getByText(/Teto do servidor: 300 s/)).toBeTruthy();
  expect(box.getByText(/Teto do servidor: 100/)).toBeTruthy();
  expect(box.getByText(/caso itabirito real de 45 µm não é atingível/)).toBeTruthy();
});

test('submits_expected_request_body', async () => {
  const calls = serve(() => Response.json(ok));
  render(<DesignStudio onOpen={vi.fn()} />);
  const box = within(section());
  fireEvent.change(box.getByLabelText('Origem do Wi (concentração)'), { target: { value: 'A' } });
  fireEvent.click(box.getByLabelText('Permitida: Flotação'));
  fireEvent.click(box.getByLabelText('Proibida: Remoagem'));
  run();
  await screen.findByRole('table', { name: 'Alternativas ranqueadas' });
  expect(calls).toEqual([
    {
      path: '/api/design/concentration',
      body: {
        apertures_um: [1000, 500, 250, 125, 63],
        species: [
          { id: 'magnetita', density_t_m3: 5.2, fe_percent: 72.4, sio2_percent: 0.5 },
          { id: 'ganga', density_t_m3: 2.65, fe_percent: 0.5, sio2_percent: 95 },
        ],
        feed_solids_tph: [
          [8, 6],
          [14, 10],
          [22, 12],
          [20, 10],
          [10, 6],
          [6, 4],
        ],
        feed_solids_percent: 35,
        bond_wi_kwh_t: { value: 12, origin: 'A' },
        min_fe_percent: 65,
        max_sio2_percent: 6,
        product_p80_um: 150,
        min_fe_recovery_percent: null,
        allowed_technologies: ['magnetic', 'spiral', 'deslime', 'regrind'],
        forbidden_technologies: ['regrind'],
        max_flotation_stages: 2,
        max_scavengers: 1,
        max_regrinds: 1,
        search_method: 'differential_evolution',
        seed: 0,
        evaluations_per_candidate: 30,
        max_candidates: 60,
        time_budget_s: 300,
      },
    },
  ]);
});

test('recuperação mínima preenchida vai como número e todas permitidas vão como null', async () => {
  const calls = serve(() => Response.json(ok));
  render(<DesignStudio onOpen={vi.fn()} />);
  fireEvent.change(within(section()).getByLabelText('Recuperação mínima de Fe'), {
    target: { value: '85' },
  });
  run();
  await screen.findByRole('table', { name: 'Alternativas ranqueadas' });
  expect(calls[0]?.body).toMatchObject({
    min_fe_recovery_percent: 85,
    allowed_technologies: null,
    forbidden_technologies: [],
  });
});

test('shows_alternatives_table_with_grade_and_recovery', async () => {
  serve(() => Response.json(ok));
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  const table = await screen.findByRole('table', { name: 'Alternativas ranqueadas' });
  const rows = within(table).getAllByRole('row');
  expect(rows).toHaveLength(3); // cabeçalho + 2
  const first = within(rows[1] as HTMLElement);
  expect(first.getByText('1')).toBeTruthy();
  expect(first.getByText('Magnética, remoagem e magnética de limpeza')).toBeTruthy();
  expect(first.getByText('67,50')).toBeTruthy();
  expect(first.getByText('91,20')).toBeTruthy();
  expect(first.getByText('18,40')).toBeTruthy();
  expect(first.getByText('mag>reg>mag')).toBeTruthy();
  expect(within(rows[2] as HTMLElement).getByText('Pareto')).toBeTruthy();
  expect(within(rows[1] as HTMLElement).queryByText('Pareto')).toBeNull();
  expect(screen.getByText('Projeto encontrado (ok)')).toBeTruthy();
  expect(screen.getByText('Flotação simples')).toBeTruthy(); // rejeitados, em <details>
  expect(screen.getByText(/Nenhum ponto atingiu o teor mínimo de Fe\./)).toBeTruthy();
});

test('shows_diagnosis_and_no_open_button_when_infeasible_request', async () => {
  serve(() =>
    Response.json({
      status: 'infeasible_request',
      alternatives: [],
      diagnosis: ['Fe mínimo 70 % excede o teor máximo da espécie rica (72,4 %) após a ganga.'],
      memory: { status: 'infeasible_request' },
    }),
  );
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  const why = await screen.findByRole('list', { name: 'Diagnóstico' });
  expect(within(why).getByText(/Fe mínimo 70 %/)).toBeTruthy();
  expect(screen.getByText('Pedido inviável (infeasible_request)')).toBeTruthy();
  expect(screen.queryByRole('button', { name: /Abrir na simulação/ })).toBeNull();
  expect(screen.queryByRole('table', { name: 'Alternativas ranqueadas' })).toBeNull();
});

test('open_in_simulation_loads_selected_alternative_project_and_switches_tab', async () => {
  serve(() => Response.json(ok));
  const onOpen = vi.fn();
  render(<DesignStudio onOpen={onOpen} />);
  run();
  await screen.findByRole('table', { name: 'Alternativas ranqueadas' });
  const buttons = screen.getAllByRole('button', { name: /Abrir na simulação/ });
  expect(buttons).toHaveLength(2);
  fireEvent.click(buttons[1] as HTMLElement);
  expect(onOpen).toHaveBeenCalledTimes(1);
  expect(onOpen).toHaveBeenCalledWith(projectOf('Alternativa 2'));
});

test('shows_stopped_by_notice_and_origin_d_notes', async () => {
  serve(() => Response.json({ ...ok, stopped_by: 'time' }));
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  expect((await screen.findByText(/lista cortada, não prova inviabilidade/)).textContent).toMatch(
    /tempo/,
  );
  const notes = screen.getByRole('list', { name: 'Hipóteses e limites' });
  expect(within(notes).getByText(/origem D/)).toBeTruthy();
  expect(screen.getByRole('list', { name: 'Dados que faltam' })).toBeTruthy();
});

test('server_error_in_role_alert', async () => {
  serve(() => Response.json({ message: 'Espécies sem teor de Fe' }, { status: 400 }));
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  expect((await screen.findByRole('alert')).textContent).toContain('Espécies sem teor de Fe');
});

test('client_validation_blocks_fe_above_100', () => {
  const calls = serve(() => Response.json(ok));
  render(<DesignStudio onOpen={vi.fn()} />);
  const box = within(section());
  fireEvent.change(box.getByLabelText('Fe mínimo no produto'), { target: { value: '101' } });
  fireEvent.change(box.getByLabelText('SiO₂ máximo no produto'), { target: { value: '120' } });
  run();
  expect(box.getByLabelText('Fe mínimo no produto').getAttribute('aria-invalid')).toBe('true');
  expect(box.getByLabelText('SiO₂ máximo no produto').getAttribute('aria-invalid')).toBe('true');
  expect(box.getAllByText(/entre 0 e 100/).length).toBeGreaterThanOrEqual(2);
  expect(calls).toEqual([]);
});

test('validation: exatamente duas espécies, com teores', () => {
  const calls = serve(() => Response.json(ok));
  render(<DesignStudio onOpen={vi.fn()} />);
  fireEvent.change(within(section()).getByLabelText('Espécies (nome, densidade, Fe %, SiO₂ %)'), {
    target: { value: 'magnetita 5,2 72,4 0,5' },
  });
  run();
  expect(screen.getByText(/exatamente duas espécies/, { selector: 'small.error' })).toBeTruthy();
  expect(calls).toEqual([]);
});

test('a11y: todos os campos têm rótulo e o botão de rodar é um botão', () => {
  render(<DesignStudio onOpen={vi.fn()} />);
  const box = within(section());
  for (const label of [
    'Malha da concentração (aberturas)',
    'Espécies (nome, densidade, Fe %, SiO₂ %)',
    'Alimentação da concentração (sólidos por classe)',
    'Sólidos da alimentação da concentração',
    'Bond Wi (concentração)',
    'Origem do Wi (concentração)',
    'Fe mínimo no produto',
    'SiO₂ máximo no produto',
    'P80 do produto',
    'Recuperação mínima de Fe',
    'Máximo de estágios de flotação',
    'Máximo de scavengers',
    'Máximo de remoagens',
    'Método de busca da síntese',
    'Semente da síntese',
    'Avaliações por candidato',
    'Máximo de candidatos',
    'Orçamento de tempo',
  ]) {
    expect(box.getByLabelText(label), label).toBeTruthy();
  }
  expect(box.getByRole('group', { name: 'Tecnologias permitidas' })).toBeTruthy();
  expect(box.getByRole('group', { name: 'Tecnologias proibidas' })).toBeTruthy();
  expect(box.getByRole('button', { name: 'Sintetizar circuitos' })).toBeTruthy();
});

test('infeasible_request com alternativas não oferece abrir na simulação', async () => {
  serve(() => Response.json({ ...ok, status: 'infeasible_request' }));
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  await screen.findByText('Pedido inviável (infeasible_request)');
  expect(screen.queryByRole('button', { name: /Abrir na simulação/ })).toBeNull();
  expect(screen.queryByText(/Abrir substitui o projeto/)).toBeNull();
});

test('mais de 20 aberturas é recusado no cliente, sem chamar o servidor', () => {
  const calls = serve(() => Response.json(ok));
  render(<DesignStudio onOpen={vi.fn()} />);
  const grid = Array.from({ length: 21 }, (_, i) => String(1000 - i * 10)).join(' ');
  fireEvent.change(within(section()).getByLabelText('Malha da concentração (aberturas)'), {
    target: { value: grid },
  });
  run();
  expect(screen.getByText(/no máximo 20 aberturas/)).toBeTruthy();
  expect(calls).toHaveLength(0);
});

test('no_feasible mostra o diagnóstico e nenhuma tabela', async () => {
  serve(() =>
    Response.json({
      status: 'no_feasible',
      alternatives: [],
      diagnosis: ['Nenhum candidato atingiu as especificações.'],
      memory: {},
    }),
  );
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  expect(await screen.findByText('Nenhum circuito viável (no_feasible)')).toBeTruthy();
  expect(screen.getByRole('list', { name: 'Diagnóstico' })).toBeTruthy();
  expect(screen.queryByRole('table', { name: 'Alternativas ranqueadas' })).toBeNull();
  expect(screen.queryByRole('button', { name: /Abrir na simulação/ })).toBeNull();
});

test('energia nula aparece como traço', async () => {
  const [first, second] = ok.alternatives ?? [];
  serve(() =>
    Response.json({
      ...ok,
      alternatives: [{ ...first, metrics: metrics(67.5, 91.2, null) }, second],
    }),
  );
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  const table = await screen.findByRole('table', { name: 'Alternativas ranqueadas' });
  expect(within(within(table).getAllByRole('row')[1] as HTMLElement).getByText('—')).toBeTruthy();
});

test('ok com listas vazias não quebra', async () => {
  serve(() => Response.json({ status: 'ok', alternatives: [], rejected: [], memory: {} }));
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  expect(await screen.findByText('Projeto encontrado (ok)')).toBeTruthy();
  expect(screen.queryByRole('table', { name: 'Alternativas ranqueadas' })).toBeNull();
  expect(screen.queryByText(/Candidatos rejeitados/)).toBeNull();
});

test('erro 5xx e falha de rede aparecem em alerta', async () => {
  serve(() => Response.json({ detail: 'boom' }, { status: 500 }));
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  expect((await screen.findByRole('alert')).textContent).toContain('Dados inválidos');
  cleanup();
  vi.stubGlobal('fetch', () => Promise.reject(new TypeError('network')));
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  expect((await screen.findByRole('alert')).textContent).toContain('Núcleo indisponível');
});
