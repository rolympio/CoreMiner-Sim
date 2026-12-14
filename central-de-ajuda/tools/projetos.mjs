// Gera os projetos-exercício da aula 02 dirigindo a interface real (sem gravar).
import { chromium } from 'file:///D:/Repos/lemo-opuscar/node_modules/playwright-core/index.mjs';
import fs from 'node:fs';
const out = new URL('../projetos/', import.meta.url).pathname.slice(1);
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 1920, height: 1080 }, acceptDownloads: true });
const p = await ctx.newPage();
await p.goto('http://127.0.0.1:5173/');
await p.waitForSelector('.react-flow__node');
await p.keyboard.down('Shift');
await p.mouse.move(230, 60); await p.mouse.down(); await p.mouse.move(1500, 540, { steps: 10 }); await p.mouse.up();
await p.keyboard.up('Shift');
await p.keyboard.press('Delete');
await p.locator('.react-flow__pane').click({ position: { x: 800, y: 400 } });
await p.getByLabel('Nome', { exact: true }).fill('Mistura e divisão (aula 02)');
await p.getByRole('button', { name: 'Misturador ideal' }).click();
await p.getByRole('button', { name: 'Divisor ideal' }).click();
const sb = await p.getByTestId('rf__node-splitter-1').boundingBox();
await p.mouse.move(sb.x + 40, sb.y + 30); await p.mouse.down(); await p.mouse.move(sb.x + 500, sb.y + 60, { steps: 20 }); await p.mouse.up();
const hs = await p.locator('.react-flow__handle').evaluateAll(n => n.map(e => { const r = e.getBoundingClientRect(); return [e.closest('.react-flow__node').dataset.id, e.dataset.handleid, Math.round(r.x + r.width / 2), Math.round(r.y + r.height / 2)]; }));
const src = hs.find(h => h[0] === 'mixer-1' && h[1] === 'product'), dst = hs.find(h => h[0] === 'splitter-1' && h[1] === 'feed');
await p.mouse.move(src[2], src[3]); await p.mouse.down(); await p.mouse.move(dst[2], dst[3], { steps: 25 }); await p.mouse.up();
await p.getByTestId('rf__node-mixer-1').click({ position: { x: 20, y: 10 } });
const rows = ['acima de 1.000', '500 a 1.000', '250 a 500', '125 a 250', '63 a 125', 'abaixo de 63'];
const feeds = { first: [[12, 15, 15, 10, 5, 3], 90], second: [[4, 8, 10, 8, 6, 4], 60] };
for (const port of ['first', 'second']) {
  await p.getByRole('button', { name: `Adicionar alimentação na porta ${port}` }).click();
  const fs_ = p.locator('fieldset', { hasText: `Alimentação na porta ${port}` });
  for (let i = 0; i < 6; i++) await fs_.getByLabel(`Sólidos por tamanho e mineral: ${rows[i]}, minério`).fill(String(feeds[port][0][i]));
  await fs_.getByLabel('Água').fill(String(feeds[port][1]));
}
const save = async (name) => {
  const [d] = await Promise.all([p.waitForEvent('download'), p.getByRole('button', { name: 'Salvar' }).click()]);
  await d.saveAs(out + name);
};
await p.getByTestId('rf__node-splitter-1').click({ position: { x: 20, y: 10 } });
console.log('fração padrão:', await p.getByLabel(/Fração/).inputValue());
await save('02-inicial.json');
await p.getByLabel(/Fração/).fill('0,3');
await save('02-solucao.json');
await p.getByLabel(/Fração/).fill('0,5');
await save('02-exercicio-0_5.json');
// comportamento de desfazer/refazer
await p.getByRole('button', { name: 'Desfazer' }).click();
console.log('após desfazer:', await p.getByLabel(/Fração/).inputValue().catch(() => 'painel mudou'));
console.log(await p.locator('aside').innerText().then(t => t.slice(0, 150)));
await b.close();
