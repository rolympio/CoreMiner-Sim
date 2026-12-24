import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import type { Project } from './model';
import { PlantStudio } from './PlantStudio';

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

const project = {
  format_version: 1,
  name: 'Teste',
  apertures_um: [100],
  species: [],
  units: [],
  connections: [],
  feeds: [],
  measurements: [],
} as unknown as Project;

test('mostra o resultado do estudo e as lacunas de preço', async () => {
  const study = {
    request: { currency: 'BRL' },
    energy: { annual_kwh: 52.9e6, kwh_per_t_feed: 15.1, simultaneous_demand_kw: 7560 },
    capex_total: 0,
    missing_power: [],
    missing_prices: ['moinho'],
    notes: ['Estimativa conceitual; não é orçamento nem cotação.'],
  };
  const fetchMock = vi.fn(() =>
    Promise.resolve(
      new Response(JSON.stringify(study), {
        status: 200,
        headers: { 'content-type': 'application/json' },
      }),
    ),
  );
  vi.stubGlobal('fetch', fetchMock);
  render(<PlantStudio project={project} />);
  fireEvent.click(screen.getByRole('button', { name: 'Calcular' }));
  expect(await screen.findByText(/Necessitam cotação: moinho/)).toBeTruthy();
  expect(screen.getByText(/GWh\/ano/)).toBeTruthy();
});

test('recusa eficiência fora de 0 a 1 sem chamar a API', () => {
  const fetchMock = vi.fn();
  vi.stubGlobal('fetch', fetchMock);
  render(<PlantStudio project={project} />);
  fireEvent.change(screen.getByLabelText(/Eficiência/), { target: { value: '1.5' } });
  fireEvent.click(screen.getByRole('button', { name: 'Calcular' }));
  expect(screen.getByRole('alert').textContent).toContain('Eficiência');
  expect(fetchMock).not.toHaveBeenCalled();
});

test('recusa JSON adicional inválido e envia o válido junto com o estudo', async () => {
  const fetchMock = vi.fn(() => Promise.resolve(new Response('{}', { status: 422 })));
  vi.stubGlobal('fetch', fetchMock);
  render(<PlantStudio project={project} />);
  const extra = screen.getByLabelText(/Campos adicionais/);
  fireEvent.change(extra, { target: { value: '[1]' } });
  fireEvent.click(screen.getByRole('button', { name: 'Calcular' }));
  expect(screen.getByRole('alert').textContent).toContain('JSON');
  expect(fetchMock).not.toHaveBeenCalled();
  fireEvent.change(extra, { target: { value: '{"installation_factor": 0.3}' } });
  fireEvent.click(screen.getByRole('button', { name: 'Calcular' }));
  await vi.waitFor(() => {
    expect(fetchMock).toHaveBeenCalled();
  });
  const request = (fetchMock.mock.calls[0] as unknown as [Request])[0];
  expect(await request.text()).toContain('"installation_factor":0.3');
});

test('tarifa incompleta é recusada e completa vai no corpo da requisição', async () => {
  const fetchMock = vi.fn(() => Promise.resolve(new Response('{}', { status: 422 })));
  vi.stubGlobal('fetch', fetchMock);
  render(<PlantStudio project={project} />);
  fireEvent.change(screen.getByLabelText(/Energia na ponta/), { target: { value: '1' } });
  fireEvent.click(screen.getByRole('button', { name: 'Calcular' }));
  expect(screen.getByRole('alert').textContent).toContain('Tarifa');
  expect(fetchMock).not.toHaveBeenCalled();
  const values: Record<string, string> = {
    'Energia fora de ponta': '0.5',
    'Demanda na ponta': '10',
    'Demanda fora de ponta': '5',
    'Fração dos kWh': '0.2',
    Tributos: '0.25',
    'Fonte da tarifa': 'fictícia',
    'Data-base': '2026-12',
  };
  for (const [label, value] of Object.entries(values)) {
    fireEvent.change(screen.getByLabelText(new RegExp(label)), { target: { value } });
  }
  fireEvent.click(screen.getByRole('button', { name: 'Calcular' }));
  await vi.waitFor(() => {
    expect(fetchMock).toHaveBeenCalled();
  });
  const request = (fetchMock.mock.calls[0] as unknown as [Request])[0];
  const sent = await request.text();
  expect(sent).toContain('"energy_offpeak_per_kwh":0.5');
  expect(sent).toContain('"tax_rate":0.25');
});
