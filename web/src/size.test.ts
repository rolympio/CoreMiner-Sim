import { expect, test } from 'vitest';
import { classLabels, fromUm, sizeUnitFor, toUm } from './size';

test('pelotas em cm, o resto em µm, sem erro de arredondamento', () => {
  expect(sizeUnitFor(['core.mixer', 'pelletizing.roller_screen'])).toBe('cm');
  expect(sizeUnitFor(['grinding.ball_mill_pbm'])).toBe('µm');
  expect(fromUm(12500, 'cm')).toBe(1.25);
  expect(toUm(1.6, 'cm')).toBe(16000);
  expect(classLabels([16000, 9000], 'cm')).toEqual(['acima de 1,6', '0,9 a 1,6', 'abaixo de 0,9']);
  expect(classLabels([], 'cm')).toEqual([]);
});
