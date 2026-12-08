/** Tamanhos são sempre gravados em µm; pelotamento é mostrado em cm. */
export type SizeUnit = 'µm' | 'cm';

const UM_PER: Record<SizeUnit, number> = { µm: 1, cm: 10_000 };
const tidy = (v: number) => Number(v.toPrecision(10));

export const sizeUnitFor = (types: string[]): SizeUnit =>
  types.some((t) => t.startsWith('pelletizing.')) ? 'cm' : 'µm';

export const fromUm = (um: number, unit: SizeUnit) => tidy(um / UM_PER[unit]);
export const toUm = (value: number, unit: SizeUnit) => tidy(value * UM_PER[unit]);

/** Rótulo de cada classe, da mais grossa ao fundo. */
export function classLabels(apertures: number[], unit: SizeUnit): string[] {
  const a = apertures.map((v) => fromUm(v, unit).toLocaleString('pt-BR'));
  if (a.length === 0) return [];
  return [
    `acima de ${a[0] ?? ''}`,
    ...a.slice(1).map((lower, i) => `${lower} a ${a[i] ?? ''}`),
    `abaixo de ${a.at(-1) ?? ''}`,
  ];
}
