// Passos reutilizáveis dos cenários (sempre pela interface real).
import path from 'node:path';
import { ROOT } from './lib.mjs';
export const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
export const projeto = (f) => path.join(ROOT, 'projetos', f);
export const ROWS6 = ['acima de 1.000', '500 a 1.000', '250 a 500', '125 a 250', '63 a 125', 'abaixo de 63'];
/** Seleciona tudo por retângulo (Shift+arrastar) e apaga; sai rápido da borda para não deslocar a vista. */
export async function esvaziar(s, { visivel = true } = {}) {
  const { page } = s;
  await s.move(225, 70, visivel ? 700 : 50);
  await page.keyboard.down('Shift'); await page.mouse.down();
  await page.mouse.move(1500, 470, { steps: visivel ? 60 : 8 }); await sleep(300);
  await page.mouse.move(1500, 548, { steps: 3 });
  await page.mouse.up(); await page.keyboard.up('Shift'); await sleep(300);
  await page.keyboard.press('Delete'); await sleep(500);
  if ((await page.locator('.react-flow__node').count()) !== 0) throw new Error('fluxograma não ficou vazio');
}
/** Insere um bloco pelo nome na paleta (rola a lista até o botão). */
export async function inserir(s, nome) {
  await s.click(s.page.getByRole('button', { name: nome, exact: true }));
  await sleep(600);
}
export async function selecionar(s, id) { await s.click(s.page.getByTestId(`rf__node-${id}`), { dx: -60, dy: -25 }); }
export async function porta(s, unit, id) { return s.page.locator(`[data-id="${unit}"] .react-flow__handle[data-handleid="${id}"]`); }
export async function ligar(s, from, fp, to, tp) {
  const a = await (await porta(s, from, fp)).boundingBox(), z = await (await porta(s, to, tp)).boundingBox();
  await s.drag([a.x + a.width / 2, a.y + a.height / 2], [z.x + z.width / 2, z.y + z.height / 2], 1100);
}
export async function arrastarBloco(s, id, dx, dy) {
  const b = await s.page.getByTestId(`rf__node-${id}`).boundingBox();
  await s.drag([b.x + 40, b.y + 30], [b.x + 40 + dx, b.y + 30 + dy], 900);
}
export async function resultados(page) { return page.locator('section.results').innerText(); }
/** Linha da tabela de correntes -> células. */
export function linha(texto, prefixo) { return texto.split('\n').find((l) => l.startsWith(prefixo))?.split('\t'); }
