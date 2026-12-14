// Aula 05 — Moagem em circuito fechado (reconstrução do exemplo).
import { session } from './lib.mjs';
import { sleep, ROWS6, esvaziar, inserir, selecionar, ligar, resultados } from './passos.mjs';
const s = await session('05');
const { page } = s;
const blocos = { m1: 'mixer-1', moinho: null, m2: 'mixer-2', ciclone: null };
let ids = [];
const idsAgora = async () => page.locator('.react-flow__node').evaluateAll((n) => n.map((e) => e.dataset.id));
const mover = async (id, x, y) => { const b = await page.getByTestId(`rf__node-${id}`).boundingBox(); await s.drag([b.x + 40, b.y + 30], [x + 40, y + 30], 900); };
const renomear = async (id, nome) => {
  await selecionar(s, id);
  await s.type(page.getByLabel('Nome (tag)'), nome, { ms: 450 });
  await s.click(page.getByRole('button', { name: 'Renomear' }));
  await sleep(300);
};

await s.say('s01', async () => { await sleep(2500); await esvaziar(s); await s.shot('05-vazio', 'Fluxograma vazio'); });
await s.say('s02', async () => {
  for (const n of ['Misturador ideal', 'Moinho de bolas (PBM)', 'Misturador ideal', 'Hidrociclone (curva de partição)']) await inserir(s, n);
  ids = await idsAgora();
  if (ids.length !== 4) throw new Error('esperava 4 blocos: ' + ids);
  await s.shot('05-empilhados', 'Quatro blocos inseridos');
  // do último (por cima) para o primeiro
  await mover(ids[3], 1150, 240); await mover(ids[2], 800, 150); await mover(ids[1], 440, 80); await mover(ids[0], 260, 390);
  await s.shot('05-posicionados', 'Blocos posicionados');
});
await s.say('s03', async () => {
  const [a, b, c, d] = ids;
  await renomear(a, 'misturador'); await renomear(b, 'moinho'); await renomear(c, 'caixa'); await renomear(d, 'ciclone');
  await s.shot('05-nomes', 'Blocos com os nomes do exemplo');
});
await s.say('s04', async () => {
  await ligar(s, 'misturador', 'product', 'moinho', 'feed');
  await ligar(s, 'moinho', 'product', 'caixa', 'first');
  await ligar(s, 'caixa', 'product', 'ciclone', 'feed');
  await s.shot('05-ligado-parcial', 'Três ligações feitas');
  await ligar(s, 'ciclone', 'underflow', 'misturador', 'second');
  await sleep(800);
  if ((await page.locator('.react-flow__edge').count()) !== 4) throw new Error('esperava 4 ligações');
  await s.shot('05-ligado', 'Reciclo fechado: underflow do ciclone volta ao misturador');
});
await s.say('s05', async () => {
  await selecionar(s, 'misturador');
  await s.click(page.getByRole('button', { name: 'Adicionar alimentação na porta first' }));
  const fs = page.locator('fieldset', { hasText: 'Alimentação na porta first' });
  const v = [20, 25, 20, 15, 12, 8];
  for (let i = 0; i < 6; i++) await s.type(fs.getByLabel(`Sólidos por tamanho e mineral: ${ROWS6[i]}, minério`), String(v[i]), { ms: 400 });
  await s.type(fs.getByLabel('Água'), '40', { ms: 400 });
  await selecionar(s, 'caixa');
  await s.click(page.getByRole('button', { name: 'Adicionar alimentação na porta second' }));
  await s.type(page.locator('fieldset', { hasText: 'Alimentação na porta second' }).getByLabel('Água'), '200', { ms: 400 });
  await s.shot('05-alimentacoes', 'Alimentações configuradas');
});
let nossa = '';
await s.say('s06', async () => {
  await s.click(page.getByRole('button', { name: 'Simular' }));
  await sleep(1800);
  nossa = await resultados(page);
  if (!/Reciclo convergido em 12 iterações/.test(nossa) || !/Carga circulante \(ciclone\): 249,6%/.test(nossa) || !/resíduo final 2\.2e-9 t\/h/.test(nossa)) throw new Error('convergência diverge: ' + nossa.slice(0, 300));
  await s.shot('05-simulado', 'Simulação da montagem manual');
});
await s.say('s07', async () => {
  const sel = page.getByLabel('Abrir exemplo');
  await s.move(...(await s.center(sel)), 800);
  await sel.selectOption('grinding'); await sleep(1500);
  await s.click(page.getByRole('button', { name: 'Simular' })); await sleep(1800);
  const exemplo = await resultados(page);
  const tab = (t) => t.split('\n').filter((l) => l.includes('\t') && !l.startsWith('Corrente')).sort().join('\n');
  if (tab(nossa) !== tab(exemplo)) throw new Error('tabela difere do exemplo:\n' + tab(nossa) + '\n---\n' + tab(exemplo));
  await s.shot('05-exemplo', 'Exemplo salvo simulado: mesma tabela');
});
console.log(await s.finish());
