/** Marcas 1-2-5 de um eixo logarítmico dentro de [min, max]. */
export function logTicks(min: number, max: number): number[] {
  const ticks: number[] = [];
  for (let e = Math.floor(Math.log10(min)); e <= Math.ceil(Math.log10(max)); e += 1) {
    for (const m of [1, 2, 5]) {
      const tick = m * 10 ** e;
      if (tick >= min && tick <= max) ticks.push(tick);
    }
  }
  return ticks;
}
