import { cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import type { components } from './api/schema';
import { DesignStudio } from './DesignStudio';

type DesignResponse = components['schemas']['DesignResponse'];

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const project: components['schemas']['Project'] = {
  format_version: 1,
  name: 'Moagem projetada',
  apertures_um: [1000, 500, 250, 125, 63],
  species: [{ id: 'minério', density_t_m3: 3.5 }],
  units: [],
  connections: [],
  feeds: [],
  measurements: [],
};

// Mesma forma do DesignResponse real (ver tests/test_api_design.py e schema.d.ts).
const ok: DesignResponse = {
  status: 'ok',
  mill: {
    diameter_m: 3.81,
    length_m: 5.72,
    absorbed_power_kw: 1423.5,
    ball_filling: 0.35,
    critical_speed_fraction: 0.75,
    n_mills: 1,
  },
  cyclones: {
    n_units: 4,
    n_spare: 1,
    params: {
      cyclone_cm: 38.1,
      inlet_cm: 10,
      vortex_cm: 12.7,
      apex_cm: 6.4,
      free_vortex_cm: 120,
      d50_factor: 1,
      split_factor: 1,
      sharpness_factor: 1,
      pressure_factor: 1,
    },
    pressure_kpa: 85.2,
    d50c_um: 140.3,
    warnings: ['Pressão perto do limite usual.'],
  },
  project,
  achieved_p80_um: 151.5,
  circulating_load_percent: 398.7,
  cyclone_feed_solids_percent: 52.1,
  specific_energy_kwh_t: 9.41,
  bond_check_kwh_t: 6.0,
  diagnosis: [],
  missing_data: ['Cinética medida do moinho (usada a de exemplo).'],
  experimental: ['Enchimento de bolas 0,35 (hipótese, origem D).'],
  search: { method: 'differential_evolution', evaluations: 624 },
  memory: { status: 'ok', solver: { search_seed: '0' } },
};

const infeasible: DesignResponse = {
  status: 'infeasible',
  diagnosis: ['P80 alvo (5 µm) abaixo da menor abertura da malha (63 µm).'],
  missing_data: [],
  experimental: [],
  memory: { status: 'infeasible' },
};

/** Responde ao POST do projeto e guarda o corpo enviado. */
function serve(response: () => Response) {
  const bodies: unknown[] = [];
  vi.stubGlobal('fetch', async (request: Request) => {
    bodies.push(await request.clone().json());
    return response();
  });
  return bodies;
}

const run = () => {
  fireEvent.click(screen.getByRole('button', { name: 'Projetar' }));
};

test('envia a requisição esperada, com limite de carga vazio como null', async () => {
  const bodies = serve(() => Response.json(ok));
  render(<DesignStudio onOpen={vi.fn()} />);
  fireEvent.change(screen.getByLabelText('Origem do Wi'), { target: { value: 'A' } });
  fireEvent.change(screen.getByLabelText('Método de busca'), {
    target: { value: 'dual_annealing' },
  });
  run();
  await screen.findByRole('table', { name: 'Moinho de bolas' });
  expect(bodies).toEqual([
    {
      apertures_um: [1000, 500, 250, 125, 63],
      species: [{ id: 'minério', density_t_m3: 3.5 }],
      feed_solids_tph: [[20], [25], [20], [15], [12], [8]],
      feed_solids_percent: 70,
      bond_wi_kwh_t: { value: 12, origin: 'A' },
      target_p80_um: 150,
      p80_tolerance: 0.02,
      max_mill_power_kw: null,
      max_circulating_load_percent: null,
      seed: 0,
      search_method: 'dual_annealing',
      max_confirm_simulations: 120,
    },
  ]);
});

test('limite de carga circulante preenchido vai como número', async () => {
  const bodies = serve(() => Response.json(ok));
  render(<DesignStudio onOpen={vi.fn()} />);
  expect(screen.getByText(/padrão 400% \(hipótese, origem D\)/)).toBeTruthy();
  fireEvent.change(screen.getByLabelText('Carga circulante máxima'), { target: { value: '250' } });
  run();
  await screen.findByRole('table', { name: 'Moinho de bolas' });
  expect(bodies[0]).toMatchObject({ max_circulating_load_percent: 250 });
});

test('mostra as tabelas do moinho e dos ciclones, P80 e listas', async () => {
  serve(() => Response.json(ok));
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  const mill = await screen.findByRole('table', { name: 'Moinho de bolas' });
  expect(within(mill).getByRole('row', { name: /Diâmetro.*3,81/ })).toBeTruthy();
  expect(
    within(mill).getByRole('row', { name: /Potência absorvida total.*1\.423,5/ }),
  ).toBeTruthy();
  expect(within(mill).getByRole('row', { name: /Enchimento de bolas.*35/ })).toBeTruthy();
  const battery = screen.getByRole('table', { name: 'Bateria de ciclones' });
  expect(within(battery).getByRole('row', { name: /Em operação.*4/ })).toBeTruthy();
  expect(within(battery).getByRole('row', { name: /Reserva.*1/ })).toBeTruthy();
  expect(within(battery).getByRole('row', { name: /Pressão.*85,2/ })).toBeTruthy();
  expect(screen.getByText(/\+1,00 %/)).toBeTruthy(); // 151,5 contra 150
  expect(screen.getByText('Pressão perto do limite usual.')).toBeTruthy();
  const hypotheses = screen.getByRole('list', { name: 'Hipóteses e limites' });
  expect(hypotheses.textContent).toContain('Enchimento de bolas 0,35');
  expect(screen.getByRole('list', { name: 'Dados que faltam' }).textContent).toContain('Cinética');
  expect(
    screen.getByText('Estimativa preliminar de engenharia; não validada com dados de planta.'),
  ).toBeTruthy();
  expect(screen.getByText(/"search_seed": "0"/)).toBeTruthy();
});

test('inviável: mostra o diagnóstico como veio e não oferece exportar', async () => {
  serve(() => Response.json(infeasible));
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  const why = await screen.findByRole('list', { name: 'Por que não foi possível' });
  expect(why.textContent).toBe('P80 alvo (5 µm) abaixo da menor abertura da malha (63 µm).');
  expect(screen.queryByRole('button', { name: 'Abrir na simulação' })).toBeNull();
});

test('mostra as origens A a E ao lado do Wi', () => {
  render(<DesignStudio onOpen={vi.fn()} />);
  const origin = screen.getByLabelText('Origem do Wi');
  const labels = within(origin)
    .getAllByRole('option')
    .map((o) => o.textContent);
  expect(labels).toEqual([
    'A medido na amostra',
    'B material comparável',
    'C literatura',
    'D hipótese de engenharia',
    'E desconhecido',
  ]);
});

test('desativa a semente nos métodos determinísticos e diz por quê', () => {
  render(<DesignStudio onOpen={vi.fn()} />);
  const seed = screen.getByLabelText('Semente');
  expect(seed.hasAttribute('disabled')).toBe(false);
  for (const method of ['direct', 'shgo']) {
    fireEvent.change(screen.getByLabelText('Método de busca'), { target: { value: method } });
    expect(seed.hasAttribute('disabled')).toBe(true);
    expect(screen.getByText(/determinístico: a semente não é usada/)).toBeTruthy();
  }
  expect(screen.getByText(/pode terminar sem projeto viável/)).toBeTruthy();
  fireEvent.change(screen.getByLabelText('Método de busca'), { target: { value: 'bayesian' } });
  expect(seed.hasAttribute('disabled')).toBe(false);
  expect(screen.getByRole('option', { name: 'Bayesiano (experimental)' })).toBeTruthy();
  expect(screen.getByText(/Mais lento, sem vantagem comprovada neste benchmark/)).toBeTruthy();
  expect(screen.getByText(/orçamento de busca é fixo \(624 avaliações\)/)).toBeTruthy();
});

test('Abrir na simulação entrega o projeto', async () => {
  serve(() => Response.json(ok));
  const onOpen = vi.fn();
  render(<DesignStudio onOpen={onOpen} />);
  run();
  fireEvent.click(await screen.findByRole('button', { name: 'Abrir na simulação' }));
  expect(onOpen).toHaveBeenCalledWith(project);
  expect(
    screen.getByText(
      'O projeto substitui o atual na aba de simulação; Ctrl+Z na aba de simulação desfaz.',
    ),
  ).toBeTruthy();
});

test('linhas repetidas do servidor aparecem todas, sem aviso de chave', async () => {
  const errors = vi.spyOn(console, 'error').mockImplementation(() => undefined);
  serve(() => Response.json({ ...infeasible, diagnosis: ['Mesma linha.', 'Mesma linha.'] }));
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  const why = await screen.findByRole('list', { name: 'Por que não foi possível' });
  expect(within(why).getAllByRole('listitem')).toHaveLength(2);
  expect(errors).not.toHaveBeenCalled();
  errors.mockRestore();
});

test('mostra o erro do servidor num alerta', async () => {
  serve(() => Response.json({ message: 'Bond Wi deve ser maior que zero' }, { status: 400 }));
  render(<DesignStudio onOpen={vi.fn()} />);
  run();
  expect((await screen.findByRole('alert')).textContent).toContain('Bond Wi deve ser maior');
});

test('validação local bloqueia P80 negativo', () => {
  const bodies = serve(() => Response.json(ok));
  render(<DesignStudio onOpen={vi.fn()} />);
  fireEvent.change(screen.getByLabelText('P80 alvo'), { target: { value: '-5' } });
  run();
  expect(screen.getByLabelText('P80 alvo').getAttribute('aria-invalid')).toBe('true');
  expect(screen.getByText('Informe um número maior que zero.')).toBeTruthy();
  expect(bodies).toEqual([]);
});

test('alimentação com número de classes diferente da malha é recusada', () => {
  const bodies = serve(() => Response.json(ok));
  render(<DesignStudio onOpen={vi.fn()} />);
  fireEvent.change(screen.getByLabelText('Alimentação nova (sólidos por classe)'), {
    target: { value: '10\n20' },
  });
  run();
  expect(screen.getByText(/6 linhas/)).toBeTruthy();
  expect(bodies).toEqual([]);
});
