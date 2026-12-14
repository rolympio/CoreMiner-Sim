import { session, ROOT } from './lib.mjs';
import path from 'node:path';
const s = await session('02'); const { page } = s;
const n = async (t) => console.log(t, await page.locator('.react-flow__node').count());
const wait = (ms) => new Promise(r => setTimeout(r, ms));
await page.locator('input[type=file]').setInputFiles(path.join(ROOT, 'projetos', '02-solucao.json')); await wait(1000);
await page.getByLabel('Abrir exemplo').selectOption('grinding'); await wait(1200);
await page.keyboard.down('Shift'); await s.move(225,70,300); await page.mouse.down(); await page.mouse.move(1500,545,{steps:20}); await page.mouse.up(); await page.keyboard.up('Shift'); await page.keyboard.press('Delete');
await n('delete');
const nav = page.getByRole('navigation', { name: 'Equipamentos' });
const [nx, ny] = await s.center(nav); await s.move(nx, ny, 300);
for (let i = 0; i < 60; i++) { const more = await nav.evaluate((e) => e.scrollTop + e.clientHeight < e.scrollHeight - 2); if (!more) break; await page.mouse.wheel(0, 140); await wait(70); }
const btn = page.getByRole('button', { name: 'Misturador ideal' });
console.log('box', JSON.stringify(await btn.boundingBox()), await nav.evaluate(e => [e.scrollTop, e.clientHeight, e.scrollHeight]));
await s.click(btn); await wait(800); await n('misturador');
await s.finish();
