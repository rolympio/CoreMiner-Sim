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
