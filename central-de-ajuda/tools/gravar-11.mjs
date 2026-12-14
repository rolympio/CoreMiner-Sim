// Aula 11 — Minério de ferro.
import { session } from './lib.mjs';
import { sleep, resultados, linha, selecionar } from './passos.mjs';
const s = await session('11');
const { page } = s;
await s.say('s01', async () => {
  const sel = page.getByLabel('Abrir exemplo');
  await s.move(...(await s.center(sel)), 800); await sel.selectOption('iron_ore'); await sleep(1800);
  await s.shot('11-aberto', 'Exemplo Minério de ferro: britagem e concentração');
  await selecionar(s, 'entrada');
  await page.getByRole('button', { name: 'Adicionar alimentação na porta first' }).count(); // alimentação já existe
  await s.shot('11-entrada', 'Bloco entrada com a alimentação');
});
await s.say('s02', async () => {
  await sleep(1500);
  await s.click(page.getByRole('button', { name: 'Simular' })); await sleep(2200);
  const t = await resultados(page);
  if (!/Carga circulante \(peneira\): 59,4%/.test(t)) throw new Error('carga circulante diverge');
  await s.shot('11-simulado', 'Resultado: reciclo da peneira com 59,4% de carga circulante');
});
await s.say('s03', async () => {
  const r = page.getByRole('row', { name: /filtro · underflow \(produto\)/ });
  await r.scrollIntoViewIfNeeded(); await sleep(800);
  const c = (await r.innerText()).split('\t');
  if (c[1] !== '153,70' || c[8] !== '68,78') throw new Error('concentrado diverge: ' + c);
  const [x, y] = await s.center(r); await s.move(x - 300, y, 900); await sleep(600); await s.move(x + 400, y, 1500);
  await s.shot('11-concentrado', 'filtro · underflow (produto): concentrado final');
});
await s.say('s04', async () => {
  const t = await resultados(page);
  const e = linha(t, 'alimentação → entrada · first'), f = linha(t, 'filtro · underflow (produto)');
  // colunas: 0 nome,1 sólidos,2 água,3 %sól,4 dens,5 P80,6 hematita %,7 quartzo %,8 Fe %,9 SiO2 %,10 rec Fe
  const num = (x) => parseFloat(x.replace(/\./g, '').replace(',', '.'));
  const hemFeed = num(e[1]) * num(e[6]) / 100, hemProd = num(f[1]) * num(f[6]) / 100;
  const rec = (100 * hemProd) / hemFeed;
  console.log('hematita alimentação', hemFeed.toFixed(2), 'produto', hemProd.toFixed(2), 'recuperação', rec.toFixed(2));
  if (Math.abs(rec - 84.0) > 0.1) throw new Error('recuperação de hematita diverge: ' + rec);
  await s.shot('11-hematita', 'Linhas da alimentação e do concentrado com % de hematita');
  await sleep(3000);
});
await s.say('s05', async () => {
  const t = await resultados(page);
  const prods = ['espiral · tailings (produto)', 'flotacao · froth (produto)', 'filtro · underflow (produto)', 'filtro · overflow (produto)'];
  const rec = prods.map((p) => linha(t, p)[10]);
  console.log('recuperações Fe:', rec.join(' | '));
  if (rec.join('|') !== '10,5|5,1|84,0|0,4') throw new Error('recuperações divergem: ' + rec);
  const soma = rec.reduce((a, x) => a + parseFloat(x.replace(',', '.')), 0);
  if (Math.abs(soma - 100) > 0.05) throw new Error('soma ' + soma);
  await s.shot('11-recuperacoes', 'Coluna Recuperação Fe (%) nas quatro correntes de produto');
  await sleep(1500);
});
console.log(await s.finish());
