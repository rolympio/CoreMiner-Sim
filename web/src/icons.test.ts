import { expect, test } from 'vitest';
import { glyphFor, grouped } from './icons';

test('agrupa a paleta e não perde plugins desconhecidos', () => {
  const types = [{ type: 'core.mixer' }, { type: 'comminution.hpgr' }, { type: 'acme.novo' }];
  expect(grouped(types).map(([title]) => title)).toEqual([
    'Britagem e moagem',
    'Fluxo e personalizados',
    'Outros (plugins)',
  ]);
  expect(glyphFor('acme.novo')).toBe('generic');
});
