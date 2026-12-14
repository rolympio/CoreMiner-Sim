import { expect, test } from 'vitest';
import { applyImport, describeImport, type ImportPreview } from './importData';
import type { UnitNode } from './model';

function node(id: string, feeds: UnitNode['data']['feeds'], measured?: Record<string, number[]>) {
  return {
    id,
    type: 'unit',
    position: { x: 0, y: 0 },
    data: { type: 'core.splitter', params: {}, feeds, ...(measured ? { measured } : {}) },
  } as UnitNode;
}

const nodes = [
  node('a', { feed: { solids_tph: [[1], [2]], water_tph: 5 } }, { out: [90, 40] }),
  node('b', {}),
];

const preview: ImportPreview = {
  feeds: [
    {
      target: { unit: 'a', port: 'feed' },
      solids_tph: [[3], [4]],
      water_tph: 7,
      total_solids_tph: 7,
    },
    {
      target: { unit: 'gone', port: 'feed' },
      solids_tph: [[1]],
      water_tph: 1,
      total_solids_tph: 1,
    },
  ],
  measurements: [
    { source: { unit: 'a', port: 'out' }, passing_percent: [80, 30] },
    { source: { unit: 'b', port: 'out' }, passing_percent: [70, 20] },
  ],
  warnings: [],
};

test('aplica alimentações e medidas nos blocos existentes', () => {
  const result = applyImport(nodes, preview);
  expect(result[0]?.data.feeds.feed).toEqual({ solids_tph: [[3], [4]], water_tph: 7 });
  expect(result[0]?.data.measured?.out).toEqual([80, 30]);
  expect(result[1]?.data.measured?.out).toEqual([70, 20]);
});

test('não cria alimentação em bloco sem aquela porta e não altera a entrada', () => {
  const before = structuredClone(nodes);
  const result = applyImport(nodes, preview);
  expect(result[1]?.data.feeds).toEqual({});
  expect(nodes).toEqual(before);
});

test('descreve o antes e o depois, marcando o que será substituído', () => {
  const { feeds, measurements } = describeImport(nodes, preview);
  expect(feeds).toEqual([{ key: 'a.feed', before: 3, after: 7, waterBefore: 5, waterAfter: 7 }]);
  expect(measurements).toEqual([
    { key: 'a.out', replaces: true },
    { key: 'b.out', replaces: false },
  ]);
});

test('alimentação ignorada na descrição também é ignorada ao aplicar', () => {
  const { feeds } = describeImport(nodes, preview);
  const applied = applyImport(nodes, preview).flatMap((n) => Object.keys(n.data.feeds));
  expect(feeds).toHaveLength(1);
  expect(applied).toEqual(['feed']);
});
