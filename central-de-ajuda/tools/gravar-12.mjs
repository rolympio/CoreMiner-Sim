// Aula 12 — Pelotamento.
import { session } from './lib.mjs';
import { sleep, resultados, linha, selecionar } from './passos.mjs';
const s = await session('12');
const { page } = s;
await s.say('s01', async () => {
  const sel = page.getByLabel('Abrir exemplo');
  await s.move(...(await s.center(sel)), 800); await sel.selectOption('pelletizing'); await sleep(1800);
  await s.shot('12-aberto', 'Exemplo Pelotamento em circuito fechado');
});
await s.say('s02', async () => {
  await selecionar(s, 'disco'); await sleep(800);
  const painel = await page.getByLabel('Propriedades', { exact: true }).innerText();
  if (!/Tamanho característico da pelota/.test(painel) || !/Uniformidade dos tamanhos/.test(painel)) throw new Error('parâmetros do disco divergem');
  await s.shot('12-disco', 'Disco: tamanho característico e uniformidade');
  await sleep(2500);
});
await s.say('s03', async () => {
  await selecionar(s, 'peneira'); await sleep(800);
  const painel = await page.getByLabel('Propriedades', { exact: true }).innerText();
  if (!/Corte inferior/.test(painel) || !/Corte superior/.test(painel)) throw new Error('parâmetros da peneira divergem');
  await s.shot('12-peneira', 'Peneira de rolos: corte inferior e superior');
  await sleep(2000);
});
await s.say('s04', async () => {
  await sleep(1000);
  await s.click(page.getByRole('button', { name: 'Simular' })); await sleep(2000);
  const t = await resultados(page);
  if (!/Reciclo convergido em 3 iterações/.test(t) || !/Carga circulante \(peneira\): 28,9%/.test(t)) throw new Error('cabeçalho diverge');
  const p = linha(t, 'peneira · product (produto)');
  if (p[1] !== '100,00' || p[5] !== '1,35') throw new Error('produto diverge: ' + p);
  await s.shot('12-simulado', 'Resultado do circuito de pelotamento');
});
await s.say('s05', async () => {
  const t = await resultados(page);
  const g = linha(t, 'disco · green_balls'), o = linha(t, 'peneira · oversize'), u = linha(t, 'peneira · undersize'), r = linha(t, 'retorno · product');
  if (g[1] !== '128,94' || o[1] !== '10,25' || u[1] !== '18,69' || r[1] !== '28,94') throw new Error('correntes divergem');
  const row = page.getByRole('row', { name: /disco · green_balls/ });
  const [x, y] = await s.center(row); await s.move(x - 300, y, 900); await sleep(900);
  await s.shot('12-correntes', 'Correntes do circuito: bolas verdes, grossos, finos, retorno e produto');
  await sleep(2500);
});
console.log(await s.finish());
