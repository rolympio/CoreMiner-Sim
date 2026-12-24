import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import type { Project } from './model';
import { DEFAULT_CONFIG, parseConfig, VirtualPlant } from './VirtualPlant';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const project = {
  format_version: 1,
  name: 'Moagem de teste',
  apertures_um: [100],
  species: [],
  units: [{ id: 'moinho' }],
  connections: [],
  feeds: [],
  measurements: [],
} as unknown as Project;

const status = (extra: Record<string, unknown> = {}) => ({
  warning: 'Experimental, classe D. Não validado com dados industriais reais.',
  banner: 'PLANTA VIRTUAL / SIMULADO',
  active: true,
  state: { ua: 'ready', da: 'ready' },
  running: false,
  sim_time_s: 12,
  speed: 1,
  overruns: 0,
  max_step_ms: 3.2,
  error: null,
  protocols: 'UA + DA',
  revision: 1,
  ua_endpoint: 'opc.tcp://127.0.0.1:4840/CoreMiner/VirtualPlant',
  ua_namespace: 'urn:coreminer:virtual-plant:1',
  da_progid: 'CoreMiner.VirtualPlant.DA.1',
  solver_warnings: [],
  ...extra,
});

const tag = {
  id: 'Feed.moinho.first.Solids.SP',
  unit: 't/h',
  description: 'Comando do atuador',
  writable: true,
  low: 0,
  high: 200,
  value: 100,
  quality: 'Good',
  timestamp: '2026-12-24T20:00:00+00:00',
  sim_time_s: 12,
  group: 'Feed',
  ua_nodeid: 'ns=2;s=Feed.moinho.first.Solids.SP',
  da_itemid: 'Feed.moinho.first.Solids.SP',
};

const json = (body: unknown, code = 200) =>
  new Response(JSON.stringify(body), {
    status: code,
    headers: { 'content-type': 'application/json' },
  });

function route(handler: (url: string, request: Request) => Response | undefined) {
  const fetchMock = vi.fn((request: Request) => {
    const url = new URL(request.url).pathname;
    return Promise.resolve(handler(url, request) ?? json({}, 404));
  });
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}

test('mostra o aviso permanente e o circuito aberto antes de iniciar', () => {
  route((url) =>
    url === '/api/virtual-plant/status'
      ? json(status({ active: false, state: { ua: 'off', da: 'off' } }))
      : undefined,
  );
  render(<VirtualPlant project={project} />);
  expect(screen.getByText('PLANTA VIRTUAL / SIMULADO')).toBeTruthy();
  expect(screen.getByText(/Não validado com dados industriais reais/)).toBeTruthy();
  expect(screen.getByText(/Circuito aberto: Moagem de teste/)).toBeTruthy();
  expect(screen.getByRole('button', { name: 'Iniciar' })).toBeTruthy();
});

test('inicia a sessão enviando o projeto e a configuração', async () => {
  let started: unknown = null;
  route((url, request) => {
    if (url === '/api/virtual-plant/status') return json(status({ active: false }));
    if (url === '/api/virtual-plant/session') {
      void request
        .clone()
        .json()
        .then((b) => {
          started = b;
        });
      return json(status());
    }
    if (url === '/api/virtual-plant/tags') return json([tag]);
    if (url === '/api/virtual-plant/writes') return json([]);
    return undefined;
  });
  render(<VirtualPlant project={project} />);
  fireEvent.click(await screen.findByRole('button', { name: 'Iniciar' }));
  expect(await screen.findByText(/Endpoint UA:/)).toBeTruthy();
  expect(screen.getByText('CoreMiner.VirtualPlant.DA.1')).toBeTruthy();
  await waitFor(() => {
    expect(started).not.toBeNull();
  });
  const body = started as { project: { name: string }; config: { format_version: number } };
  expect(body.project.name).toBe('Moagem de teste');
  expect(body.config.format_version).toBe(1);
});

test('tabela exibe NodeId UA, ItemID DA, qualidade e escreve um setpoint', async () => {
  let written: unknown = null;
  route((url, request) => {
    if (url === '/api/virtual-plant/status') return json(status());
    if (url === '/api/virtual-plant/tags') return json([tag]);
    if (url === '/api/virtual-plant/writes') return json([]);
    if (url === '/api/virtual-plant/write') {
      void request
        .clone()
        .json()
        .then((b) => {
          written = b;
        });
      return json(status());
    }
    return undefined;
  });
  render(<VirtualPlant project={project} />);
  expect(await screen.findByText('ns=2;s=Feed.moinho.first.Solids.SP')).toBeTruthy();
  expect(screen.getByText('RW')).toBeTruthy();
  fireEvent.change(screen.getByLabelText('Valor para Feed.moinho.first.Solids.SP'), {
    target: { value: '130' },
  });
  fireEvent.click(screen.getByRole('button', { name: 'Aplicar' }));
  await waitFor(() => {
    expect(written).toEqual({ id: 'Feed.moinho.first.Solids.SP', value: 130 });
  });
});

test('recusa valor não numérico sem chamar a API de escrita', async () => {
  const fetchMock = route((url) => {
    if (url === '/api/virtual-plant/status') return json(status());
    if (url === '/api/virtual-plant/tags') return json([tag]);
    if (url === '/api/virtual-plant/writes') return json([]);
    return undefined;
  });
  render(<VirtualPlant project={project} />);
  await screen.findByText('RW');
  fireEvent.change(screen.getByLabelText('Valor para Feed.moinho.first.Solids.SP'), {
    target: { value: 'abc' },
  });
  fireEvent.click(screen.getByRole('button', { name: 'Aplicar' }));
  expect((await screen.findByRole('alert')).textContent).toContain('número finito');
  const writes = fetchMock.mock.calls.filter(
    (c) => new URL(c[0].url).pathname === '/api/virtual-plant/write',
  );
  expect(writes).toHaveLength(0);
});

test('configuração persistida: versão obrigatória e padrões preservados', () => {
  expect(() => parseConfig('{"format_version": 2}')).toThrow('inválido');
  expect(() => parseConfig('[]')).toThrow('inválido');
  const config = parseConfig(JSON.stringify({ format_version: 1, ua_port: 4900 }));
  expect(config.ua_port).toBe(4900);
  expect(config.settings).toEqual(DEFAULT_CONFIG.settings);
});
