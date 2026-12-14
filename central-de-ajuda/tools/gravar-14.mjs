// Aula 14 — Minha planilha: importar a planilha do laboratório indicando as colunas.
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, session } from './lib.mjs';
import { sleep, projeto } from './passos.mjs';

const s = await session('14');
const { page } = s;
const planilha = fs.readFileSync(path.join(ROOT, 'originais', '14', 'planilha.html'), 'utf8');
const botao = (nome) => page.getByRole('button', { name: nome, exact: true });
const mapa = () => page.getByRole('dialog', { name: 'Minha planilha: indique as colunas' });

await s.say('s01', async () => {
  const sel = page.getByLabel('Abrir exemplo');
  await s.click(sel);
  await sel.selectOption('iron_ore');
  await sleep(1500);
  // Visualização do arquivo .xlsx do laboratório (os dados vêm do próprio arquivo), sobre o app.
  await page.evaluate((html) => {
    const d = document.createElement('div');
    d.id = '__xl';
    d.style.cssText = 'position:fixed;inset:12% 28%;z-index:2147483000;background:#fff;color:#111;overflow:auto;padding:16px 24px;border-radius:8px;box-shadow:0 8px 40px #000a;font:14px system-ui';
    d.innerHTML = '<style>#__xl table{border-collapse:collapse;margin:6px 0 18px}#__xl td,#__xl th{border:1px solid #bbb;padding:4px 10px;min-width:90px}#__xl th{background:#eee;font-weight:400;color:#666;min-width:28px}#__xl h4{margin:10px 0 0}#__xl .rotulo{font-weight:600;margin-bottom:6px}</style><div class="rotulo">Planilha do laboratório (layout próprio, fora de ordem)</div>' + html;
    document.body.append(d);
  }, planilha);
  await sleep(500);
  await s.shot('14-planilha-lab', 'Planilha do laboratório: título, cabeçalho na linha 3 e colunas em outra ordem');
  await sleep(2500);
  await page.evaluate(() => document.getElementById('__xl')?.remove());
  await s.move(...(await s.center(botao('Minha planilha'))), 700);
  await sleep(400);
  await page.getByLabel('Planilha do laboratório').setInputFiles(projeto('14-planilha-laboratorio.xlsx'));
  await mapa().waitFor();
  await sleep(800);
  await s.shot('14-mapeamento', 'Assistente Minha planilha: primeiras linhas e colunas sugeridas pelo cabeçalho');
});

await s.say('s02', async () => {
  const d = mapa();
  const texto = await d.innerText();
  console.log('MAPEAMENTO:', texto.replace(/\n+/g, ' | ').slice(0, 400));
  if ((await d.getByLabel('Primeira linha de dados').inputValue()) !== '4') throw new Error('primeira linha sugerida diverge');
  if ((await d.getByLabel('Coluna de quartzo').inputValue()) !== '2') throw new Error('coluna do quartzo diverge');
  if ((await d.getByLabel('Coluna de hematita').inputValue()) !== '3') throw new Error('coluna da hematita diverge');
  await s.move(...(await s.center(d.getByLabel('Coluna de quartzo'))), 700);
  await sleep(900);
  await s.type(d.getByLabel('Água (t/h)'), '40');
  await sleep(500);
  await s.shot('14-colunas', 'Colunas conferidas: quartzo em B, hematita em C; água informada');
});

let dialogo = '';
await s.say('s03', async () => {
  await s.click(botao('Conferir'));
  await page.getByRole('dialog', { name: 'Conferir antes de importar' }).waitFor();
  await sleep(700);
  dialogo = await page.getByRole('dialog').innerText();
  if (!/entrada\.first/.test(dialogo) || !/142/.test(dialogo)) throw new Error('conferência diverge: ' + dialogo);
  await s.shot('14-conferencia', 'Tela de conferência da planilha do laboratório; nada foi alterado ainda');
});
console.log('CONFERÊNCIA:', dialogo.replace(/\n+/g, ' | '));

await s.say('s04', async () => {
  await s.click(page.getByRole('dialog').getByRole('button', { name: 'Importar', exact: true }));
  await sleep(900);
  if (!/Dados importados/.test(await page.locator('[role=status]').innerText())) throw new Error('aviso de importação ausente');
  await s.shot('14-importado', 'Dados do laboratório importados');
  await s.click(botao('Simular'));
  await sleep(1800);
  await s.shot('14-simulado', 'Simulação com a alimentação do laboratório');
  await sleep(400);
  await s.click(botao('Desfazer'));
  await sleep(1200);
  await s.shot('14-desfeito', 'Desfazer devolve o projeto ao estado anterior');
});

await s.say('s05', async () => {
  await s.move(...(await s.center(botao('Minha planilha'))), 700);
  await page.getByLabel('Planilha do laboratório').setInputFiles(projeto('14-planilha-defeito.xlsx'));
  await mapa().waitFor();
  await sleep(700);
  await s.click(mapa().getByRole('button', { name: 'Conferir', exact: true }));
  await sleep(1200);
  const erro = await mapa().locator('[role=alert]').innerText();
  if (!/Lab!B8/.test(erro)) throw new Error('erro diverge: ' + erro);
  console.log('ERRO:', erro);
  await s.shot('14-erro-celula', 'Célula com texto: o programa indica a aba e a célula');
  await s.type(mapa().getByLabel('Nome do mapeamento'), 'Laboratório X');
  await s.click(mapa().getByRole('button', { name: 'Salvar mapeamento' }));
  await sleep(900);
  await s.shot('14-salvar-mapeamento', 'Mapeamento salvo com nome para reaproveitar');
});
console.log(await s.finish());
