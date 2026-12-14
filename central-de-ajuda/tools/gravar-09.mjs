// Aula 09 — Personalizar blocos.
import { session } from './lib.mjs';
import { sleep, ROWS6, esvaziar, inserir, selecionar, resultados, linha } from './passos.mjs';
const s = await session('09');
const { page } = s;
await s.say('s01', async () => {
  await sleep(1200); await esvaziar(s, { visivel: false });
  await inserir(s, 'Equipamento personalizado');
  const id = (await page.locator('.react-flow__node').evaluateAll((n) => n.map((e) => e.dataset.id)))[0];
  await selecionar(s, id);
  await s.shot('09-padrao', 'Equipamento personalizado com saídas out_1 e out_2');
  const ta = page.getByLabel('Nomes das saídas');
  await s.click(ta); await page.keyboard.press('Control+a'); await page.keyboard.type('concentrado\nrejeito', { delay: 90 });
  await sleep(700);
  const portas = await page.locator('.react-flow__handle').evaluateAll((h) => h.map((x) => x.dataset.handleid));
  if (!portas.includes('concentrado') || !portas.includes('rejeito')) throw new Error('portas: ' + portas);
  await s.shot('09-saidas', 'Saídas renomeadas para concentrado e rejeito');
});
await s.say('s02', async () => {
  const mineral = (o) => page.getByLabel(`Distribuição dos minerais: ${o}, todos`);
  await s.type(mineral('concentrado'), '0,8', { ms: 450 }); await s.type(mineral('rejeito'), '0,2', { ms: 450 });
  const agua = (o) => page.getByLabel(`Distribuição da água: ${o}, valor`);
  await s.type(agua('concentrado'), '0,3', { ms: 450 }); await s.type(agua('rejeito'), '0,7', { ms: 450 });
  await s.shot('09-distribuicao', 'Distribuição de minerais (0,8/0,2) e de água (0,3/0,7)');
});
await s.say('s03', async () => {
  await s.click(page.getByText('Desenho e meus equipamentos'));
  await page.getByLabel('Ícone').selectOption('magnetic'); await sleep(600);
  await page.getByLabel('Cor').fill('#ffc857'); await sleep(600);
  await s.click(page.getByLabel(/Inverter/)); await sleep(700);
  const pos = await page.locator('.react-flow__handle').evaluateAll((h) => h.map((x) => [x.dataset.handleid, x.className.match(/handle(?:position)?-?(left|right)|react-flow__handle-(left|right)/)?.[0]]));
  console.log('posições:', JSON.stringify(pos));
  await s.shot('09-desenho', 'Ícone magnético, cor amarela e portas invertidas');
});
await s.say('s04', async () => {
  await s.type(page.getByLabel('Guardar como meu equipamento'), 'Separador magnético demo', { ms: 450 });
  await s.click(page.getByRole('button', { name: 'Guardar', exact: true }));
  await sleep(900);
  if (!/guardado em Meus equipamentos/.test((await page.locator('[role=status]').allInnerTexts()).join('|'))) throw new Error('não guardou');
  const nav = page.getByRole('navigation', { name: 'Equipamentos' }); await nav.evaluate((e) => e.scrollTo(0, 0)); await sleep(1200);
  await s.shot('09-meus', 'Seção Meus equipamentos com o novo botão');
});
await s.say('s05', async () => {
  await esvaziar(s, { visivel: false });
  await s.click(page.getByRole('button', { name: 'Separador magnético demo', exact: true }));
  await sleep(600);
  const id = (await page.locator('.react-flow__node').evaluateAll((n) => n.map((e) => e.dataset.id)))[0];
  await selecionar(s, id);
  await s.click(page.getByRole('button', { name: 'Adicionar alimentação na porta feed' }));
  const fs = page.locator('fieldset', { hasText: 'Alimentação na porta feed' });
  const v = [20, 25, 20, 15, 12, 8];
  for (let i = 0; i < 6; i++) await s.type(fs.getByLabel(`Sólidos por tamanho e mineral: ${ROWS6[i]}, minério`), String(v[i]), { ms: 350 });
  await s.type(fs.getByLabel('Água'), '40', { ms: 350 });
  await s.click(page.getByRole('button', { name: 'Simular' })); await sleep(1800);
  const t = await resultados(page);
  const c = linha(t, `${id} · concentrado (produto)`), r = linha(t, `${id} · rejeito (produto)`);
  if (!c || !r || c[1] !== '80,00' || c[2] !== '12,00' || r[1] !== '20,00' || r[2] !== '28,00') throw new Error('saídas divergem: ' + c + ' / ' + r);
  await s.shot('09-resultado', 'Saídas concentrado e rejeito: 80/12 e 20/28 t/h');
});
await s.say('s06', async () => {
  await page.reload(); await page.waitForSelector('.react-flow__node'); await sleep(1200);
  const h3 = await page.locator('nav h3').first().innerText();
  if (!/MEUS EQUIPAMENTOS/i.test(h3)) throw new Error('equipamento guardado não persistiu');
  if ((await page.locator('.react-flow__node').count()) !== 4) throw new Error('esperava o exemplo de 4 blocos');
  await s.shot('09-recarregado', 'Após recarregar: exemplo no fluxograma e Meus equipamentos preservado');
});
console.log(await s.finish());
