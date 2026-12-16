// Aula 04 — Inserir alimentação.
import { session } from './lib.mjs';
import { sleep, projeto, ROWS6, resultados, linha } from './passos.mjs';
const s = await session('04');
const { page } = s;
const fs1 = () => page.locator('fieldset', { hasText: 'Alimentação na porta first' });
const fs2 = () => page.locator('fieldset', { hasText: 'Alimentação na porta second' });
const cell = (fs, i) => fs.getByLabel(`Sólidos por tamanho e mineral: ${ROWS6[i]}, minério`);
const alerta = async () => (await page.locator('[role=alert]').allInnerTexts()).join('|');

await s.say('s01', async () => {
  await page.getByLabel('Arquivo de projeto').setInputFiles(projeto('04-inicial.json'));
  await sleep(1200);
  await s.click(page.getByTestId('rf__node-mixer-1'), { dx: -60, dy: -25 });
  await s.click(page.getByRole('button', { name: 'Adicionar alimentação na porta first' }));
  await s.type(cell(fs1(), 0), '20', { ms: 450 });
  await s.type(cell(fs1(), 1), '25', { ms: 450 });
  await s.shot('04-digitando', 'Digitação célula a célula na alimentação first');
});
await s.say('s02', async () => {
  await page.evaluate(() => navigator.clipboard.writeText('20\n25\n20\n15\n12\n8'));
  await s.click(cell(fs1(), 2));
  await page.keyboard.press('Control+a'); await page.keyboard.press('Control+v'); await sleep(900);
  if ((await cell(fs1(), 2).getAttribute('aria-invalid')) !== 'true') throw new Error('colar coluna deveria marcar inválido');
  await s.shot('04-colar-coluna', 'Coluna colada em uma célula: célula inválida, valor não aplicado');
  await sleep(2500);
  await page.evaluate(() => navigator.clipboard.writeText('20'));
  await page.keyboard.press('Control+a'); await page.keyboard.press('Control+v'); await sleep(900);
  if ((await cell(fs1(), 2).getAttribute('aria-invalid')) !== 'false') throw new Error('colar número deveria ser válido');
  await s.shot('04-colar-numero', 'Um único número colado é aceito');
});
await s.say('s03', async () => {
  await s.move(...(await s.center(fs1().getByText('Importar CSV ou Excel'))), 800);
  await sleep(700);
  await fs1().locator('input[type=file]').setInputFiles(projeto('04-alimentacao.csv')); // seletor de arquivos do sistema não aparece na gravação
  await sleep(1000);
  const v = await Promise.all([0, 1, 2, 3, 4, 5].map((i) => cell(fs1(), i).inputValue()));
  if (v.join() !== '20,25,20,15,12,8') throw new Error('importação CSV diverge: ' + v);
  await s.type(fs1().getByLabel('Água'), '40');
  await s.shot('04-importou-csv', 'Alimentação first preenchida pelo CSV; água digitada');
});
await s.say('s04', async () => {
  await s.click(page.getByRole('button', { name: 'Adicionar alimentação na porta second' }));
  await fs2().locator('input[type=file]').setInputFiles(projeto('04-alimentacao.xlsx'));
  await sleep(1000);
  const v = await Promise.all([0, 1, 2, 3, 4, 5].map((i) => cell(fs2(), i).inputValue()));
  if (v.join() !== '10,10,20,20,20,20') throw new Error('importação Excel diverge: ' + v);
  await s.type(fs2().getByLabel('Água'), '60');
  await s.shot('04-importou-xlsx', 'Alimentação second preenchida pelo Excel; água digitada');
});
await s.say('s05', async () => {
  await fs1().locator('input[type=file]').setInputFiles(projeto('04-colunas-erradas.csv'));
  await sleep(1200);
  if (!/Colunas ausentes no cabeçalho: minério/.test(await alerta())) throw new Error('aviso diverge: ' + (await alerta()));
  await s.shot('04-erro-colunas', 'Aviso: Colunas ausentes no cabeçalho: minério');
  await sleep(2000);
  await fs1().locator('input[type=file]').setInputFiles(projeto('04-alimentacao.csv'));
  await sleep(1200);
  if (await alerta()) throw new Error('aviso deveria sumir após importar o arquivo certo');
  await s.shot('04-corrigido', 'Arquivo correto importado: aviso some');
});
await s.say('s06', async () => {
  await sleep(1500);
  await s.click(page.getByRole('button', { name: 'Simular' }));
  await sleep(1500);
  const t = linha(await resultados(page), 'mixer-1 · product');
  if (t[1] !== '200,00' || t[2] !== '100,00') throw new Error('produto diverge: ' + t);
  await s.shot('04-resultado', 'Produto do misturador: 200 t/h de sólidos e 100 t/h de água');
});
console.log(await s.finish());
