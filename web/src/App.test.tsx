import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, beforeAll, expect, test, vi } from 'vitest';
import { App } from './App';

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
});
afterEach(cleanup);

test('mostra a versão do núcleo quando a API responde', async () => {
  vi.stubGlobal('fetch', () => Promise.resolve(Response.json({ status: 'ok', version: '9.9.9' })));
  render(<App />);
  expect(await screen.findByText('Núcleo 9.9.9 conectado')).toBeDefined();
});

test('avisa quando o núcleo está fora do ar', async () => {
  vi.stubGlobal('fetch', () => Promise.reject(new TypeError('offline')));
  render(<App />);
  expect(await screen.findByText('Núcleo indisponível')).toBeDefined();
});
