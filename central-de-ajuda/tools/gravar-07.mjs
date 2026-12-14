// Aula 07 — Comparar cenários.
import { session } from './lib.mjs';
import { sleep, selecionar, resultados, linha } from './passos.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './lib.mjs';
const s = await session('07');
const { page } = s;
await s.say('s01', async () => {
  await sleep(1000);
  await s.click(page.getByRole('button', { name: 'Simular' })); await sleep(1800);
  await s.click(page.getByRole('button', { name: 'Guardar cenário' })); await sleep(900);
  await s.shot('07-guardado', 'Cenário guardado: aparece Limpar cenários');
  if ((await page.getByRole('button', { name: 'Limpar cenários' }).count()) !== 1) throw new Error('cenário não guardado');
});
await s.say('s02', async () => {
  await selecionar(s, 'ciclone');
  await s.type(page.getByLabel(/Tamanho de corte/), '100', { ms: 450 });
  await sleep(500);
  await s.click(page.getByRole('button', { name: 'Simular' })); await sleep(1800);
});
await s.say('s03', async () => {
  const cap = page.getByText('Produtos por cenário');
  await cap.scrollIntoViewIfNeeded(); await sleep(1000);
  const t = await resultados(page);
  const a = linha(t, 'cenário 1 · ciclone · overflow'), b = linha(t, 'atual · ciclone · overflow');
  if (!a || !b || a[1] !== '100,00' || b[1] !== '100,00' || a[5] !== '106,7' || b[5] !== '88,5') throw new Error('tabela de cenários diverge: ' + a + ' / ' + b);
  const [x, y] = await s.center(page.getByRole('row', { name: /atual · ciclone · overflow/ }));
  await s.move(x - 250, y, 900);
  await s.shot('07-cenarios', 'Produtos por cenário: cenário 1 e atual lado a lado');
});
await s.say('s04', async () => {
  await page.getByLabel('Resultados', { exact: true }).evaluate((e) => e.scrollTo(0, 120));
  await sleep(2500);
  await s.shot('07-grafico', 'Gráfico de passante: tracejado é o cenário guardado');
});
await s.say('s05', async () => {
  await page.getByLabel('Resultados', { exact: true }).evaluate((e) => e.scrollTo(0, 0));
  const [dl] = await Promise.all([page.waitForEvent('download'), s.click(page.getByRole('button', { name: 'Salvar' }))]);
  const f = path.join(ROOT, 'originais', '07', 'projeto-salvo.json');
  await dl.saveAs(f);
  if (/cenário|scenario/i.test(fs.readFileSync(f, 'utf8'))) throw new Error('o arquivo contém cenários');
  await s.click(page.getByRole('button', { name: 'Limpar cenários' })); await sleep(900);
  if ((await page.getByText('Produtos por cenário').count()) !== 0) throw new Error('cenários não limpos');
  await s.shot('07-limpo', 'Cenários removidos');
});
console.log(await s.finish());
