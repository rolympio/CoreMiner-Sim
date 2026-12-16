// Aula 08 — Medições e Plitt (dados sintéticos).
import { session } from './lib.mjs';
import { sleep, projeto, selecionar, resultados } from './passos.mjs';
const s = await session('08');
const { page } = s;
const MEDIDO = '79,4 53,7 33,1 17,6 5,3';
const status = async () => (await page.locator('[role=status]').allInnerTexts()).join('|');

await s.say('s01', async () => {
  await page.getByLabel('Arquivo de projeto').setInputFiles(projeto('08-inicial.json'));
  await sleep(1500);
  await selecionar(s, 'ciclone');
  await s.shot('08-ciclone', 'Hidrociclone (Plitt) selecionado: parâmetros e fatores F1–F4 em 1');
  const f1 = await page.getByLabel('Ajuste do corte (F1)').inputValue();
  if (f1 !== '1' && f1 !== '1.0') throw new Error('F1 inicial: ' + f1);
  await page.getByText('Calibrar F1–F4').scrollIntoViewIfNeeded(); await sleep(1500);
  await s.shot('08-calibrar', 'Bloco Calibrar F1–F4');
});
await s.say('s02', async () => {
  await s.click(page.getByText('Dados medidos (para comparar)'));
  await s.type(page.getByLabel('Medido na saída underflow'), MEDIDO, { ms: 450 });
  await sleep(600);
  await s.shot('08-medido', 'Passante medida (sintética) digitada para a saída underflow');
});
await s.say('s03', async () => {
  const campo = page.getByLabel('Fração da água ao underflow (medida)');
  await s.type(campo, '0,22', { ms: 450 });
  await s.click(page.getByRole('button', { name: 'Calibrar', exact: true }));
  await sleep(1500);
});
await s.say('s04', async () => {
  const msg = await status();
  const m = msg.match(/Calibrado\. Desvio RMS no underflow: ([\d.,]+) → ([\d.,]+) pontos %/);
  if (!m) throw new Error('aviso de calibração diverge: ' + msg);
  console.log('RMS:', m[1], '→', m[2]);
  await s.shot('08-calibrado', 'Aviso de calibração com desvio RMS antes e depois');
  await page.getByLabel('Ajuste do corte (F1)').scrollIntoViewIfNeeded(); await sleep(800);
  const f = await Promise.all(['Ajuste do corte (F1)', 'Ajuste da divisão de polpa (F2)', 'Ajuste da nitidez (F3)', 'Ajuste da pressão (F4)'].map((n) => page.getByLabel(n).inputValue()));
  console.log('F1..F4:', f.join(' '));
  await s.shot('08-fatores', 'Fatores F1–F4 após a calibração');
  await sleep(1500);
});
await s.say('s05', async () => {
  await s.click(page.getByRole('button', { name: 'Simular' }));
  await sleep(1800);
  const t = await resultados(page);
  if (!/Quadrados: medido/.test(t)) throw new Error('sem legenda de medido');
  await page.getByLabel('ciclone · underflow').scrollIntoViewIfNeeded().catch(() => {});
  await page.getByText(/Passante acumulado/).first().scrollIntoViewIfNeeded(); await sleep(1500);
  await s.shot('08-medido-simulado', 'Passante: quadrados medidos sobre a curva simulada do underflow');
});
await s.say('s06', async () => {
  await sleep(1500);
  await s.shot('08-limites', 'Resultado final da aula (limites no texto)');
});
console.log(await s.finish());
