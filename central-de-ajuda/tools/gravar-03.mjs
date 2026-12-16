// Aula 03 — Abrir configurações.
import { session, ROOT } from './lib.mjs';
import path from 'node:path';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const s = await session('03');
const { page } = s;
const pane = () => page.locator('.react-flow__pane');

await s.say('s01', async () => {
  await page.getByLabel('Arquivo de projeto').setInputFiles(path.join(ROOT, 'projetos', '02-solucao.json'));
  await sleep(1200);
  await s.shot('03-aberto', 'Projeto da aula 02 aberto');
  await s.click(pane(), { dx: 0, dy: 150 });
  await s.shot('03-projeto', 'Painel Propriedades mostrando o Projeto');
});
await s.say('s02', async () => {
  const f = page.getByLabel(/Peneiras/);
  const [x, y] = await s.center(f);
  await s.move(x, y, 900);
  await sleep(2500);
  const species = page.getByLabel(/Minerais/);
  const [x2, y2] = await s.center(species);
  await s.move(x2, y2, 900);
  await sleep(1500);
});
await s.say('s03', async () => {
  const f = page.getByLabel(/Peneiras/);
  await s.click(f);
  await page.keyboard.press('End');
  await page.keyboard.type(' 38', { delay: 160 });
  await sleep(900);
  const t = await page.locator('section.results').innerText();
  if (!/Malha alterada: alimentações redistribuídas preservando a tonelagem total/.test(t)) throw new Error('aviso de malha diverge');
  await s.shot('03-malha', 'Malha com a abertura 38 e o aviso de redistribuição');
});
await s.say('s04', async () => {
  await s.click(page.getByTestId('rf__node-mixer-1'), { dx: -60, dy: -25 });
  await s.shot('03-misturador', 'Misturador selecionado: Parâmetros e alimentações com sete faixas');
  const aside = page.getByRole('complementary', { name: 'Propriedades' });
  const [x, y] = await s.center(aside);
  await s.move(x, y + 150, 900);
  await page.mouse.wheel(0, 300);
  await sleep(2500);
});
await s.say('s05', async () => {
  await page.getByRole('complementary', { name: 'Propriedades' }).evaluate((e) => e.scrollTo(0, 0));
  await sleep(500);
  await s.type(page.getByLabel('Número de entradas'), '3');
  await sleep(1000);
  const ports = await page.locator('[data-id="mixer-1"] .react-flow__handle').evaluateAll((h) => h.map((x) => x.dataset.handleid));
  if (!ports.includes('input_3')) throw new Error('porta input_3 não apareceu');
  await s.shot('03-tres-entradas', 'Misturador com três entradas: nova porta input_3');
});
await s.say('s06', async () => {
  await s.click(pane(), { dx: 0, dy: 150 });
  await s.shot('03-volta-projeto', 'De volta ao painel Projeto');
});
console.log(await s.finish());
