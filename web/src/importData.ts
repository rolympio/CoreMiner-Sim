import type { components } from './api/schema';
import type { UnitNode } from './model';

export type ImportPreview = components['schemas']['ImportPreview'];

export type FeedChange = {
  key: string;
  before: number;
  after: number;
  waterBefore: number;
  waterAfter: number;
};
export type MeasuredChange = { key: string; replaces: boolean };

const total = (matrix: number[][]) =>
  matrix.reduce((sum, row) => sum + row.reduce((a, b) => a + b, 0), 0);

/** O que a importação mudaria: só as alimentações que existem no projeto e todas as medidas. */
export function describeImport(nodes: UnitNode[], preview: ImportPreview) {
  const feeds: FeedChange[] = [];
  for (const feed of preview.feeds) {
    const current = nodes.find((n) => n.id === feed.target.unit)?.data.feeds[feed.target.port];
    if (!current) continue;
    feeds.push({
      key: `${feed.target.unit}.${feed.target.port}`,
      before: total(current.solids_tph),
      after: feed.total_solids_tph,
      waterBefore: current.water_tph,
      waterAfter: feed.water_tph,
    });
  }
  const measurements: MeasuredChange[] = preview.measurements.map((m) => ({
    key: `${m.source.unit}.${m.source.port}`,
    replaces: Boolean(nodes.find((n) => n.id === m.source.unit)?.data.measured?.[m.source.port]),
  }));
  return { feeds, measurements };
}

/** Devolve novos blocos com os dados importados; os de entrada não são alterados. */
export function applyImport(nodes: UnitNode[], preview: ImportPreview): UnitNode[] {
  return nodes.map((node) => {
    const feeds = { ...node.data.feeds };
    for (const feed of preview.feeds) {
      if (feed.target.unit === node.id && feed.target.port in feeds) {
        feeds[feed.target.port] = { solids_tph: feed.solids_tph, water_tph: feed.water_tph };
      }
    }
    const incoming = preview.measurements.filter((m) => m.source.unit === node.id);
    if (incoming.length === 0) return { ...node, data: { ...node.data, feeds } };
    const measured = { ...node.data.measured };
    for (const m of incoming) measured[m.source.port] = m.passing_percent;
    return { ...node, data: { ...node.data, feeds, measured } };
  });
}

/** Conteúdo do arquivo em base64, sem o prefixo "data:". */
export function fileToBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => {
      reject(new Error('Não foi possível ler o arquivo'));
    };
    reader.onload = () => {
      const url = typeof reader.result === 'string' ? reader.result : '';
      resolve(url.replace(/^data:[^,]*,/, ''));
    };
    reader.readAsDataURL(file);
  });
}
