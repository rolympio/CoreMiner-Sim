import { expect, test } from 'vitest';
import { record, redo, start, undo } from './history';

test('desfaz, refaz e descarta o futuro ao editar', () => {
  let h = record(record(start('a'), 'b'), 'c');
  expect(record(h, 'c')).toBe(h);
  h = undo(h);
  expect(h.present).toBe('b');
  expect(redo(h).present).toBe('c');
  expect(record(h, 'd').future).toEqual([]);
  expect(undo(start('x')).present).toBe('x');
  expect(redo(start('x')).present).toBe('x');
});
