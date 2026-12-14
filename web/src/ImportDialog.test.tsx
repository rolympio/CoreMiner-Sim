import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import { ImportDialog } from './ImportDialog';
import type { ImportPreview } from './importData';
import type { UnitNode } from './model';

afterEach(cleanup);

const nodes = [
  {
    id: 'a',
    type: 'unit',
    position: { x: 0, y: 0 },
    data: {
      type: 'core.splitter',
      params: {},
      feeds: { feed: { solids_tph: [[1], [2]], water_tph: 5 } },
    },
  },
] as UnitNode[];

const preview: ImportPreview = {
  feeds: [
    {
      target: { unit: 'a', port: 'feed' },
      solids_tph: [[3], [4]],
      water_tph: 7,
      total_solids_tph: 7,
    },
  ],
  measurements: [],
  warnings: ['A alimentação x está vazia (sólidos e água em zero).'],
};

test('mostra antes e depois e os avisos, sem alterar nada', () => {
  render(<ImportDialog preview={preview} nodes={nodes} onConfirm={vi.fn()} onCancel={vi.fn()} />);
  expect(screen.getByRole('dialog', { name: 'Conferir antes de importar' })).toBeTruthy();
  expect(screen.getByText('3 → 7')).toBeTruthy();
  expect(screen.getByText('5 → 7')).toBeTruthy();
  expect(screen.getByRole('alert').textContent).toContain('está vazia');
});

test('Cancelar não importa; Importar confirma', () => {
  const onConfirm = vi.fn();
  const onCancel = vi.fn();
  render(
    <ImportDialog preview={preview} nodes={nodes} onConfirm={onConfirm} onCancel={onCancel} />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }));
  expect(onCancel).toHaveBeenCalledOnce();
  expect(onConfirm).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: 'Importar' }));
  expect(onConfirm).toHaveBeenCalledOnce();
});

test('planilha sem dados não pode ser importada', () => {
  const vazio: ImportPreview = { feeds: [], measurements: [], warnings: [] };
  render(<ImportDialog preview={vazio} nodes={nodes} onConfirm={vi.fn()} onCancel={vi.fn()} />);
  expect(screen.getByRole('button', { name: 'Importar' }).hasAttribute('disabled')).toBe(true);
});
