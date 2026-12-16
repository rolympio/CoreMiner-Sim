// Aula 02 — Montar um fluxo. Execução: node tools/gravar-02.mjs
import { session, ROOT } from './lib.mjs';
import path from 'node:path';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const s = await session('02');
const { page } = s;
const node = (id) => page.getByTestId(`rf__node-${id}`);
const head = (id) => node(id).locator('.unit h3, .unit strong, .unit').first();
const rows = ['acima de 1.000', '500 a 1.000', '250 a 500', '125 a 250', '63 a 125', 'abaixo de 63'];
const handle = async (unit, id) => page.locator(`[data-id="${unit}"] .react-flow__handle[data-handleid="${id}"]`);
const feeds = { first: [[12, 15, 15, 10, 5, 3], '90'], second: [[4, 8, 10, 8, 6, 4], '60'] };

// s01 — fluxo pronto (projeto-solução aberto por Abrir) e simulado
await s.say('s01', async () => {
  await page.getByLabel('Arquivo de projeto').setInputFiles(path.join(ROOT, 'projetos', '02-solucao.json'));
  await sleep(1200);
  await s.click(page.getByRole('button', { name: 'Simular' }));
  await sleep(1500);
  await s.shot('02-pronto', 'Fluxo pronto: misturador, divisor e correntes calculadas');
});

// s02 — abrir o exemplo e salvar uma cópia
await s.say('s02', async () => {
  await page.reload(); await page.waitForSelector('.react-flow__node'); await sleep(800); // sessão limpa: o app reabre no exemplo de Moagem
  const sel = page.getByLabel('Abrir exemplo');
  const [x, y] = await s.center(sel);
  await s.move(x, y, 800);
  await sel.selectOption('grinding');
  await sleep(1200);
  await s.shot('02-exemplo-aberto', 'Exemplo Moagem aberto');
  const [dl] = await Promise.all([page.waitForEvent('download'), s.click(page.getByRole('button', { name: 'Salvar' }))]);
  await dl.saveAs(path.join(ROOT, 'originais', '02', 'copia-moagem.json'));
});

// s03 — limpar com seleção em retângulo + Delete
await s.say('s03', async () => {
  await s.move(225, 70, 700);
  await page.keyboard.down('Shift');
  await page.mouse.down();
  await page.mouse.move(1500, 470, { steps: 70 });
  await sleep(500);
  await page.mouse.move(1500, 548, { steps: 3 }); // borda inferior: sair rápido evita o auto-deslocamento da tela
  await s.shot('02-selecionado', 'Todos os blocos selecionados por retângulo com Shift');
  await page.mouse.up();
  await page.keyboard.up('Shift');
  await sleep(500);
  await page.keyboard.press('Delete');
  await sleep(700);
  if ((await page.locator('.react-flow__node').count()) !== 0) throw new Error('fluxograma não ficou vazio');
  await s.shot('02-vazio', 'Fluxograma vazio');
});

// s04 — nome do projeto
await s.say('s04', async () => {
  await s.click(page.locator('.react-flow__pane'), { dx: 300, dy: 100 });
  await s.type(page.getByLabel('Nome', { exact: true }), 'Mistura e divisão (aula 02)');
  await s.shot('02-projeto', 'Painel Projeto com o nome alterado');
});

// s05 — inserir blocos e posicionar
await s.say('s05', async () => {
  const nav = page.getByRole('navigation', { name: 'Equipamentos' });
  const [nx, ny] = await s.center(nav);
  await s.move(nx, ny, 600);
  for (let i = 0; i < 60; i++) {
    const more = await nav.evaluate((e) => e.scrollTop + e.clientHeight < e.scrollHeight - 2);
    if (!more) break;
    await page.mouse.wheel(0, 140); await sleep(70);
  }
  await s.shot('02-biblioteca', 'Biblioteca de equipamentos até Fluxo e personalizados');
  await s.click(page.getByRole('button', { name: 'Misturador ideal' }));
  await s.click(page.getByRole('button', { name: 'Divisor ideal' }));
  await s.shot('02-empilhados', 'Misturador e divisor inseridos, quase sobrepostos');
  const b = await node('splitter-1').boundingBox();
  await s.drag([b.x + 40, b.y + 30], [b.x + 540, b.y + 70]);
  await s.shot('02-separados', 'Divisor arrastado para a direita');
});

// s06 — ligar product → feed
await s.say('s06', async () => {
  const a = await (await handle('mixer-1', 'product')).boundingBox();
  const z = await (await handle('splitter-1', 'feed')).boundingBox();
  await s.shot('02-antes-ligar', 'Antes de ligar as portas');
  await s.drag([a.x + a.width / 2, a.y + a.height / 2], [z.x + z.width / 2, z.y + z.height / 2], 1400);
  await sleep(2000);
  if ((await page.locator('.react-flow__edge').count()) !== 1) throw new Error('ligação não criada');
  await s.shot('02-depois-ligar', 'Ligação concluída: linha entre product e feed');
});

// s07/s08 — alimentações
const alimentar = async (port) => {
  await s.click(page.getByRole('button', { name: `Adicionar alimentação na porta ${port}` }));
  const fs_ = page.locator('fieldset', { hasText: `Alimentação na porta ${port}` });
  for (let i = 0; i < 6; i++) {
    await s.type(fs_.getByLabel(`Sólidos por tamanho e mineral: ${rows[i]}, minério`), String(feeds[port][0][i]), { ms: 450 });
    await sleep(500);
  }
  await s.type(fs_.getByLabel('Água'), feeds[port][1], { ms: 450 });
  await s.shot(`02-alim-${port}`, `Alimentação da porta ${port} preenchida`);
};
await s.say('s07', async () => {
  await s.click(node('mixer-1'), { dx: -60, dy: -25 });
  await s.shot('02-misturador', 'Misturador selecionado: painel de Parâmetros');
  await alimentar('first');
});
await s.say('s08', async () => { await alimentar('second'); });

// s09 — fração
await s.say('s09', async () => {
  await s.click(node('splitter-1'), { dx: -60, dy: -25 });
  await s.shot('02-divisor', 'Divisor selecionado: Fração para a 1ª saída = 0,5');
  await s.type(page.getByLabel(/Fração/), '0,3');
  await s.shot('02-fracao', 'Fração para a 1ª saída = 0,3');
});

// s10 — simular
await s.say('s10', async () => {
  await sleep(6000);
  await s.click(page.getByRole('button', { name: 'Simular' }));
  await sleep(1800);
  await s.shot('02-resultado', 'Resultado: 30 t/h e 70 t/h de sólidos nas saídas do divisor');
  const text = await page.locator('section.results').innerText();
  if (!/splitter-1 · first \(produto\)\t30,00\t45,00/.test(text) || !/splitter-1 · second \(produto\)\t70,00\t105,00/.test(text)) throw new Error('números divergem do roteiro');
});

// s11 — etiquetas, desfazer, refazer
await s.say('s11', async () => {
  await s.click(page.getByRole('button', { name: 'Ocultar etiquetas' }));
  await s.shot('02-sem-etiquetas', 'Etiquetas ocultas');
  await s.click(page.getByRole('button', { name: 'Mostrar etiquetas' }));
  await sleep(1500);
  await s.shot('02-com-etiquetas', 'Etiquetas mostradas sobre as linhas');
  await s.click(page.getByRole('button', { name: 'Desfazer' }), { after: 900 });
  await s.shot('02-desfeito', 'Após Desfazer: aviso de resultados desatualizados');
  await s.click(page.getByRole('button', { name: 'Refazer' }), { after: 900 });
});

// s12 — exercício: 0,5
await s.say('s12', async () => {
  await s.click(node('splitter-1'), { dx: -60, dy: -25 });
  await s.type(page.getByLabel(/Fração/), '0,5');
  await sleep(5000);
  await s.click(page.getByRole('button', { name: 'Simular' }));
  await sleep(1500);
  await s.shot('02-exercicio', 'Exercício: fração 0,5 gera 50 t/h em cada saída');
  const text = await page.locator('section.results').innerText();
  if (!/splitter-1 · first \(produto\)\t50,00\t75,00/.test(text)) throw new Error('exercício diverge');
});

console.log(await s.finish());
