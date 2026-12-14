import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, test, vi } from 'vitest';
import type { components } from './api/schema';
import { MappingDialog, type SheetView } from './MappingDialog';

afterEach(cleanup);

const project = {
  species: [{ id: 'hematita' }, { id: 'quartzo' }],
  feeds: [{ target: { unit: 'entrada', port: 'first' } }],
} as unknown as components['schemas']['Project'];

const view: SheetView = {
  sheets: ['Lab'],
  sheet: 'Lab',
  rows: [
    ['Classe', 'QUARTZO', 'HEMATITA'],
    ['c0', '1', '2'],
  ],
  header_row: 1,
  columns: { hematita: 3, quartzo: 2 },
};

test('usa a sugestão do cabeçalho e envia o mapeamento escolhido', () => {
  const onPreview = vi.fn();
  render(
    <MappingDialog
      project={project}
      view={view}
      onSheet={vi.fn()}
      onPreview={onPreview}
      onCancel={vi.fn()}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Conferir' }));
  expect(onPreview).toHaveBeenCalledWith({
    sheet: 'Lab',
    first_row: 2,
    target: { unit: 'entrada', port: 'first' },
    columns: { hematita: 3, quartzo: 2 },
    kind: 'tph',
    total_tph: 0,
    water_tph: 0,
    fine_first: false,
  });
});

test('Cancelar não envia nada', () => {
  const onPreview = vi.fn();
  const onCancel = vi.fn();
  render(
    <MappingDialog
      project={project}
      view={view}
      onSheet={vi.fn()}
      onPreview={onPreview}
      onCancel={onCancel}
    />,
  );
  fireEvent.click(screen.getByRole('button', { name: 'Cancelar' }));
  expect(onCancel).toHaveBeenCalled();
  expect(onPreview).not.toHaveBeenCalled();
});
