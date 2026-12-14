// Aula 01 — Primeira simulação.
import { session } from './lib.mjs';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const s = await session('01');
const { page } = s;
const area = (name) => page.getByRole(name === 'main' ? 'main' : name === 'nav' ? 'navigation' : 'complementary', name === 'main' ? { name: 'Fluxograma' } : name === 'nav' ? { name: 'Equipamentos' } : { name: 'Propriedades' });

await s.say('s01', async () => {
  await s.shot('01-inicio', 'Tela inicial do aplicativo com o exemplo de moagem');
  for (const [loc, pause] of [[page.getByRole('navigation', { name: 'Equipamentos' }), 1400], [page.getByRole('main', { name: 'Fluxograma' }), 1800], [page.getByRole('complementary', { name: 'Propriedades' }), 1800], [page.getByLabel('Resultados', { exact: true }), 1500]]) {
    const [x, y] = await s.center(loc);
    await s.move(x, Math.min(y, 800), 1100);
    await sleep(pause);
  }
});
await s.say('s02', async () => {
  const sel = page.getByLabel('Abrir exemplo');
  const [x, y] = await s.center(sel);
  await s.move(x, y, 900);
  await sleep(500);
  await sel.selectOption('grinding');
  await sleep(1200);
  await s.shot('01-exemplo', 'Exemplo Moagem: moinho, caixa, ciclone e misturador');
});
await s.say('s03', async () => {
  await sleep(2000);
  await s.click(page.getByRole('button', { name: 'Simular' }));
  await sleep(1800);
  const t = await page.locator('section.results').innerText();
  if (!/convergido em 12 iterações/.test(t) || !/Carga circulante \(ciclone\): 249,6%/.test(t)) throw new Error('mensagem de convergência diverge do roteiro: ' + t.slice(0, 200));
  await s.shot('01-simulado', 'Resultado: reciclo convergido e carga circulante');
});
await s.say('s04', async () => {
  const row = page.getByRole('row', { name: /ciclone · overflow \(produto\)/ });
  const cells = (await row.innerText()).split('\t');
  if (cells[1] !== '100,00' || cells[5] !== '106,7') throw new Error('linha do overflow diverge: ' + cells.join('|'));
  const [x, y] = await s.center(row);
  await s.move(x - 250, y, 1200);
  await sleep(800);
  await s.move(x + 250, y, 1500);
  await s.shot('01-corrente', 'Linha ciclone · overflow (produto) na tabela de correntes');
});
await s.say('s05', async () => {
  const t = await page.locator('section.results').innerText();
  if (!/Modelo não calibrado nem validado em planta/.test(t) || !/Ainda com valores de exemplo: moinho, ciclone/.test(t)) throw new Error('avisos divergem');
  const warn = page.getByText('Ainda com valores de exemplo');
  const [x, y] = await s.center(warn);
  await s.move(x, y, 1000);
  await sleep(1500);
  await s.shot('01-avisos', 'Avisos em amarelo: modelo não validado e valores de exemplo');
});
console.log(await s.finish());
