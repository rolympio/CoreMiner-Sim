import { act, cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeAll, expect, onTestFinished, test, vi } from 'vitest';
import { App } from './App';

const spec = {
  type: 'core.splitter',
  version: '1',
  name: 'Divisor ideal',
  inputs: ['feed'],
  outputs: ['first', 'second'],
  params_schema: { properties: { fraction_to_first: { type: 'number', unit: '-' } } },
};
const example = {
  format_version: 1,
  name: 'Exemplo',
  apertures_um: [200, 100],
  species: [{ id: 'ore', density_t_m3: 3 }],
  units: [{ id: 'div', type: 'core.splitter', params: { fraction_to_first: 0.5 } }],
  connections: [],
  feeds: [{ target: { unit: 'div', port: 'feed' }, solids_tph: [[1], [1], [1]], water_tph: 1 }],
};
const stream = {
  source: { unit: 'div', port: 'first' },
  is_product: true,
  solids_tph: 1.5,
  water_tph: 0.5,
  solids_percent: 75,
  pulp_density_t_m3: 2,
  p80_um: 150,
  passing_percent: [66, 33],
  solids_by_species_tph: [1.5],
};

function serve(simulation: () => Response) {
  vi.stubGlobal('fetch', (request: Request) => {
    const { pathname } = new URL(request.url);
    if (pathname === '/api/equipment') return Promise.resolve(Response.json([spec]));
    if (pathname === '/api/projects/example') return Promise.resolve(Response.json(example));
    return Promise.resolve(simulation());
  });
}

beforeAll(() => {
  // jsdom não implementa ResizeObserver, exigido pelo React Flow.
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe = vi.fn();
      unobserve = vi.fn();
      disconnect = vi.fn();
    },
  );
  // Idem para DOMMatrixReadOnly, lido pelo React Flow ao medir nós posicionados (escala 1).
  vi.stubGlobal(
    'DOMMatrixReadOnly',
    class {
      m22 = 1;
    },
  );
});
afterEach(cleanup);

test('carrega o exemplo, simula e mostra a tabela e o gráfico', async () => {
  serve(() =>
    Response.json({
      streams: [stream],
      feeds: [],
      iterations: 0,
      residual_history: [],
      global_residual_tph: 0,
      unit_residual_tph: { moinho: 0 },
      example_units: ['moinho'],
      warnings: [],
      unit_indicators: {},
    }),
  );
  render(<App />);
  await screen.findByRole('button', { name: 'Divisor ideal' });
  fireEvent.click(screen.getByRole('button', { name: 'Simular' }));
  expect(await screen.findByRole('rowheader', { name: 'div · first (produto)' })).toBeDefined();
  expect(screen.getByRole('img', { name: 'Curvas granulométricas' })).toBeDefined();

  fireEvent.change(screen.getByLabelText('Nome'), { target: { value: 'Outro' } });
  expect(screen.getByText(/desatualizados/)).toBeDefined();
});

test('mostra o erro devolvido pelo núcleo', async () => {
  serve(() => Response.json({ message: 'div: falhou', unit: 'div' }, { status: 400 }));
  render(<App />);
  await screen.findByRole('button', { name: 'Divisor ideal' });
  fireEvent.click(screen.getByRole('button', { name: 'Simular' }));
  expect((await screen.findByRole('alert')).textContent).toContain('div: falhou');
});

test('avisa quando o núcleo está fora do ar', async () => {
  vi.stubGlobal('fetch', () => Promise.reject(new TypeError('offline')));
  render(<App />);
  expect((await screen.findByRole('alert')).textContent).toContain('Núcleo indisponível');
});

test('mostra SiO₂ mesmo sem Fe informado', async () => {
  serve(() =>
    Response.json({
      streams: [{ ...stream, fe_percent: null, sio2_percent: 42.5, fe_recovery_percent: null }],
      feeds: [],
      iterations: 0,
      residual_history: [],
      global_residual_tph: 0,
      unit_residual_tph: { div: 0 },
      example_units: [],
      warnings: [],
      unit_indicators: {},
    }),
  );
  render(<App />);
  await screen.findByRole('button', { name: 'Divisor ideal' });
  fireEvent.click(screen.getByRole('button', { name: 'Simular' }));
  expect(await screen.findByRole('columnheader', { name: 'SiO₂ (%)' })).toBeDefined();
  expect(screen.queryByRole('columnheader', { name: 'Fe (%)' })).toBeNull();
});

test('mostra gráfico de convergência quando há reciclo', async () => {
  serve(() =>
    Response.json({
      streams: [stream],
      feeds: [],
      iterations: 3,
      residual_history: [12.5, 0.4, 1e-8],
      global_residual_tph: 1e-8,
      unit_residual_tph: { div: 0 },
      example_units: [],
      warnings: [],
      unit_indicators: {},
    }),
  );
  render(<App />);
  await screen.findByRole('button', { name: 'Divisor ideal' });
  fireEvent.click(screen.getByRole('button', { name: 'Simular' }));
  expect(await screen.findByText(/Convergência do reciclo/)).toBeDefined();
  expect(screen.getByRole('img', { name: 'Histórico de convergência do reciclo' })).toBeDefined();
});

test('permite alternar correntes internas no PSD, exibe carga circulante e alterna etiquetas', async () => {
  serve(() =>
    Response.json({
      streams: [
        {
          ...stream,
          source: { unit: 'ciclone', port: 'overflow' },
          solids_tph: 100,
          is_product: true,
        },
        {
          ...stream,
          source: { unit: 'ciclone', port: 'underflow' },
          solids_tph: 250,
          is_product: false,
        },
      ],
      feeds: [],
      iterations: 6,
      residual_history: [5, 0.1, 1e-8],
      global_residual_tph: 1e-8,
      unit_residual_tph: { ciclone: 0 },
      example_units: [],
      warnings: ['div: pressão alta'],
      unit_indicators: {},
    }),
  );
  render(<App />);
  await screen.findByRole('button', { name: 'Divisor ideal' });
  const toggleLabels = screen.getByRole('button', { name: 'Ocultar etiquetas' });
  fireEvent.click(toggleLabels);
  expect(screen.getByRole('button', { name: 'Mostrar etiquetas' })).toBeDefined();

  fireEvent.click(screen.getByRole('button', { name: 'Simular' }));
  expect(await screen.findByText(/Carga circulante \(ciclone\)/)).toBeDefined();

  const internalBox = screen.getByRole('checkbox', { name: 'ciclone · underflow' });
  expect((internalBox as HTMLInputElement).checked).toBe(false);
  fireEvent.click(internalBox);
  expect((internalBox as HTMLInputElement).checked).toBe(true);
});

test('abre na aba de simulação e alterna as abas pelo teclado', async () => {
  serve(() => Response.json({}));
  render(<App />);
  await screen.findByRole('button', { name: 'Divisor ideal' });
  const sim = screen.getByRole('tab', { name: 'Process Simulation' });
  const design = screen.getByRole('tab', { name: 'Circuit Design & Optimization' });
  expect(sim.getAttribute('aria-selected')).toBe('true');
  expect(screen.getByRole('tabpanel', { name: 'Process Simulation' })).toBeDefined();
  fireEvent.keyDown(sim, { key: 'ArrowRight' });
  expect(design.getAttribute('aria-selected')).toBe('true');
  expect(document.activeElement).toBe(design);
  expect(screen.getByRole('button', { name: 'Projetar' })).toBeDefined();
  expect(screen.queryByRole('button', { name: 'Simular' })).toBeNull();
});

test('Ctrl+Z só desfaz na aba de simulação', async () => {
  const placed = {
    ...example,
    measurements: [],
    units: example.units.map((u) => ({ ...u, position: { x: 0, y: 0 } })),
  };
  vi.stubGlobal('fetch', (request: Request) => {
    const { pathname } = new URL(request.url);
    if (pathname === '/api/equipment') return Promise.resolve(Response.json([spec]));
    if (pathname === '/api/projects/example') return Promise.resolve(Response.json(placed));
    return Promise.resolve(Response.json({}));
  });
  // Relógio falso: o histórico registra 400 ms após a mudança, sem depender da carga da máquina.
  vi.useFakeTimers({ shouldAdvanceTime: true });
  onTestFinished(() => {
    vi.useRealTimers();
  });
  const settle = () => act(() => vi.advanceTimersByTimeAsync(1000));
  render(<App />);
  await screen.findByDisplayValue('Exemplo');
  await settle();
  fireEvent.change(screen.getByLabelText('Nome'), { target: { value: 'Outro' } });
  await settle();
  const undo = { key: 'z', ctrlKey: true };

  fireEvent.click(screen.getByRole('tab', { name: 'Circuit Design & Optimization' }));
  expect(fireEvent.keyDown(document.body, undo)).toBe(true); // sem preventDefault
  fireEvent.click(screen.getByRole('tab', { name: 'Process Simulation' }));
  expect(screen.getByLabelText<HTMLInputElement>('Nome').value).toBe('Outro');

  expect(fireEvent.keyDown(document.body, undo)).toBe(false);
  expect(screen.getByLabelText<HTMLInputElement>('Nome').value).toBe('Exemplo');
});

test('Abrir na simulação carrega o projeto projetado sem simular', async () => {
  const paths: string[] = [];
  // Como o núcleo serializa: posição preenchida (padrão do Project).
  const designed = {
    ...example,
    name: 'Projeto da moagem',
    measurements: [],
    units: example.units.map((u) => ({ ...u, position: { x: 0, y: 0 } })),
  };
  vi.stubGlobal('fetch', (request: Request) => {
    const { pathname } = new URL(request.url);
    paths.push(pathname);
    if (pathname === '/api/equipment') return Promise.resolve(Response.json([spec]));
    if (pathname === '/api/projects/example') return Promise.resolve(Response.json(example));
    if (pathname === '/api/design/grinding') {
      return Promise.resolve(
        Response.json({ status: 'ok', project: designed, memory: {}, diagnosis: [] }),
      );
    }
    return Promise.resolve(Response.json({}));
  });
  render(<App />);
  await screen.findByRole('button', { name: 'Divisor ideal' });
  fireEvent.click(screen.getByRole('tab', { name: 'Circuit Design & Optimization' }));
  fireEvent.click(screen.getByRole('button', { name: 'Projetar' }));
  fireEvent.click(await screen.findByRole('button', { name: 'Abrir na simulação' }));
  const sim = screen.getByRole('tab', { name: 'Process Simulation' });
  expect(sim.getAttribute('aria-selected')).toBe('true');
  expect(await screen.findByText('Projeto da moagem')).toBeDefined();
  expect(paths).not.toContain('/api/simulate');
});

test('Abrir na simulação (concentração) carrega a alternativa escolhida e troca de aba', async () => {
  const chosen = {
    ...example,
    name: 'Alternativa de concentração',
    measurements: [],
    units: example.units.map((u) => ({ ...u, position: { x: 0, y: 0 } })),
  };
  const metrics = {
    fe_grade_percent: 66,
    sio2_grade_percent: 4,
    fe_recovery_percent: 90,
    mass_recovery_percent: 40,
  };
  vi.stubGlobal('fetch', (request: Request) => {
    const { pathname } = new URL(request.url);
    if (pathname === '/api/equipment') return Promise.resolve(Response.json([spec]));
    if (pathname === '/api/projects/example') return Promise.resolve(Response.json(example));
    if (pathname === '/api/design/concentration') {
      return Promise.resolve(
        Response.json({
          status: 'ok',
          alternatives: [
            {
              topology_id: 'mag',
              description: 'Magnética',
              project: chosen,
              metrics,
              design_variables: {},
              active_constraints: [],
              missing_data: [],
            },
          ],
          memory: {},
        }),
      );
    }
    return Promise.resolve(Response.json({}));
  });
  render(<App />);
  await screen.findByRole('button', { name: 'Divisor ideal' });
  fireEvent.click(screen.getByRole('tab', { name: 'Circuit Design & Optimization' }));
  fireEvent.click(screen.getByRole('button', { name: 'Sintetizar circuitos' }));
  fireEvent.click(await screen.findByRole('button', { name: /Abrir na simulação/ }));
  expect(
    screen.getByRole('tab', { name: 'Process Simulation' }).getAttribute('aria-selected'),
  ).toBe('true');
  expect(await screen.findByText('Alternativa de concentração')).toBeDefined();
});
