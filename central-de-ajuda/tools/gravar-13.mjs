// Aula 13 — Planilha-modelo: exportar, preencher e importar.
import fs from 'node:fs';
import path from 'node:path';
import { ROOT, session } from './lib.mjs';
import { sleep, projeto } from './passos.mjs';

const s = await session('13');
const { page } = s;
const planilha = fs.readFileSync(path.join(ROOT, 'originais', '13', 'planilha.html'), 'utf8');
const alerta = async () => (await page.locator('[role=alert]').allInnerTexts()).join('|');
const botao = (nome) => page.getByRole('button', { name: nome, exact: true });

await s.say('s01', async () => {
  const sel = page.getByLabel('Abrir exemplo');
  await s.click(sel);
  await sel.selectOption('grinding');
  await sleep(1500);
  await s.shot('13-exemplo', 'Exemplo de moagem aberto');
  const baixar = page.waitForEvent('download');
  await s.click(botao('Planilha-modelo'));
  const arquivo = await baixar;
  if (!/^planilha-modelo.*\.xlsx$/.test(arquivo.suggestedFilename())) throw new Error('nome do download: ' + arquivo.suggestedFilename());
  await arquivo.saveAs(path.join(ROOT, 'originais', '13', 'capturas', 'baixado.xlsx'));
  await s.shot('13-planilha-modelo-botao', 'Botão Planilha-modelo clicado: o arquivo é baixado');
});

await s.say('s02', async () => {
  // Visualização do arquivo .xlsx gerado (as células e cores vêm do próprio arquivo), sobre o app.
  await page.evaluate((html) => {
    const d = document.createElement('div');
    d.id = '__xl';
    d.style.cssText = 'position:fixed;inset:8% 12%;z-index:2147483000;background:#fff;color:#111;overflow:auto;padding:16px 24px;border-radius:8px;box-shadow:0 8px 40px #000a;font:14px system-ui';
    d.innerHTML = '<style>#__xl table{border-collapse:collapse;margin:6px 0 18px}#__xl td,#__xl th{border:1px solid #bbb;padding:4px 10px;min-width:90px}#__xl th{background:#eee;font-weight:400;color:#666;min-width:28px}#__xl h4{margin:10px 0 0}#__xl .rotulo{font-weight:600;margin-bottom:6px}</style><div class="rotulo">Planilha-modelo (arquivo .xlsx gerado pelo CoreMiner Sim). Células amarelas = você preenche.</div>' + html;
    document.body.append(d);
  }, planilha);
  await sleep(800);
  await s.shot('13-planilha-aberta', 'Conteúdo da planilha-modelo: abas Alimentação e Dados medidos, células amarelas');
  await sleep(4000);
  await page.evaluate(() => document.getElementById('__xl')?.remove());
});

let dialogo = '';
await s.say('s03', async () => {
  await s.move(...(await s.center(botao('Importar dados'))), 700);
  await sleep(500);
  await page.getByLabel('Planilha preenchida').setInputFiles(projeto('13-planilha-preenchida.xlsx')); // o seletor do sistema não aparece na gravação
  await page.getByRole('dialog', { name: 'Conferir antes de importar' }).waitFor();
  await sleep(700);
  dialogo = await page.getByRole('dialog').innerText();
  if (!/misturador\.first/.test(dialogo) || !/ciclone\.underflow/.test(dialogo)) throw new Error('conferência diverge: ' + dialogo);
  await s.shot('13-conferencia', 'Tela de conferência: antes e depois, medidas e avisos; nada foi alterado ainda');
});
console.log('CONFERÊNCIA:', dialogo.replace(/\n+/g, ' | '));

await s.say('s04', async () => {
  await s.click(page.getByRole('dialog').getByRole('button', { name: 'Importar', exact: true }));
  await sleep(900);
  if (!/Dados importados/.test(await page.locator('[role=status]').innerText())) throw new Error('aviso de importação ausente');
  await s.shot('13-importado', 'Dados importados; o aviso lembra que Desfazer volta ao estado anterior');
  await s.click(botao('Simular'));
  await sleep(1600);
  await s.shot('13-simulado', 'Simulação com a alimentação importada');
  await sleep(500);
  await s.click(botao('Desfazer'));
  await sleep(1200);
  await s.shot('13-desfeito', 'Desfazer: o projeto volta ao estado anterior à importação');
});

await s.say('s05', async () => {
  await s.move(...(await s.center(botao('Importar dados'))), 700);
  await page.getByLabel('Planilha preenchida').setInputFiles(projeto('13-planilha-linha-inserida.xlsx'));
  await sleep(1500);
  const erro = await alerta();
  if (!/Alimentação!B2/.test(erro)) throw new Error('erro diverge: ' + erro);
  console.log('ERRO:', erro);
  await s.shot('13-erro-linha', 'Planilha com linha inserida: o programa recusa e indica a célula');
});
console.log(await s.finish());
