// Capturas reais do filme de lançamento: um clipe por cena (L02..L07), sem narração (a locução entra na montagem).
import { session } from './lib.mjs';
import { sleep, ROWS6, esvaziar, inserir, selecionar, ligar, resultados, linha } from './passos.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './lib.mjs';

const cena = process.argv[2];
const marca = (s, nome) => s.timeline.push({ kind: 'mark', nome, t: s.now() });
const rolar = (page, y) => page.getByLabel('Resultados', { exact: true }).evaluate((e, y) => e.scrollTo({ top: y, behavior: 'smooth' }), y);
const simular = async (s) => { await s.click(s.page.getByRole('button', { name: 'Simular' })); await sleep(2000); };

const cenas = {
  async L02(s) { // abertura real e exemplo demonstrativo
    await sleep(2500); marca(s, 'exemplo carregado');
    const { page } = s;
    for (const id of ['misturador', 'moinho', 'caixa', 'ciclone']) {
      const b = await page.getByTestId(`rf__node-${id}`).boundingBox();
      await s.move(b.x + b.width / 2, b.y + b.height / 2, 900); await sleep(700);
    }
    await s.shot('L02-exemplo', 'Exemplo demonstrativo de Moagem aberto');
    await sleep(1500);
  },
  async L03(s) { // construção do fluxograma
    const { page } = s;
    await sleep(1500); await esvaziar(s); marca(s, 'vazio'); await s.shot('L03-vazio', 'Espaço de trabalho vazio');
    for (const n of ['Misturador ideal', 'Moinho de bolas (PBM)', 'Misturador ideal', 'Hidrociclone (curva de partição)']) await inserir(s, n);
    const ids = await page.locator('.react-flow__node').evaluateAll((n) => n.map((e) => e.dataset.id));
    if (ids.length !== 4) throw new Error('esperava 4 blocos: ' + ids);
    const mover = async (id, x, y) => { const b = await page.getByTestId(`rf__node-${id}`).boundingBox(); await s.drag([b.x + 40, b.y + 30], [x + 40, y + 30], 900); };
    await mover(ids[3], 1150, 240); await mover(ids[2], 800, 150); await mover(ids[1], 440, 80); await mover(ids[0], 260, 390);
    marca(s, 'posicionados'); await s.shot('L03-posicionados', 'Blocos posicionados');
    const nomes = ['misturador', 'moinho', 'caixa', 'ciclone'];
    for (let i = 0; i < 4; i++) {
      await selecionar(s, ids[i]);
      await s.type(page.getByLabel('Nome (tag)'), nomes[i], { ms: 250 });
      await s.click(page.getByRole('button', { name: 'Renomear' })); await sleep(250);
    }
    await ligar(s, 'misturador', 'product', 'moinho', 'feed');
    await ligar(s, 'moinho', 'product', 'caixa', 'first');
    await ligar(s, 'caixa', 'product', 'ciclone', 'feed');
    marca(s, 'retorno'); await ligar(s, 'ciclone', 'underflow', 'misturador', 'second');
    await sleep(800);
    if ((await page.locator('.react-flow__edge').count()) !== 4) throw new Error('esperava 4 ligações');
    await s.move(1700, 900, 700); await s.shot('L03-completo', 'Circuito completo com corrente de retorno'); await sleep(2000);
  },
  async L04(s) { // configuração de equipamentos e alimentação
    const { page } = s;
    await sleep(1200);
    await selecionar(s, 'moinho'); await sleep(2500); marca(s, 'moinho'); await s.shot('L04-moinho', 'Parâmetros do moinho de bolas');
    await selecionar(s, 'ciclone'); await sleep(2000); marca(s, 'ciclone'); await s.shot('L04-ciclone', 'Parâmetros do hidrociclone');
    const campo = page.getByLabel(/Tamanho de corte/);
    await s.type(campo, '110', { ms: 450 }); marca(s, 'parametro alterado'); await sleep(1500);
    await s.shot('L04-parametro', 'd50c alterado para 110');
    await selecionar(s, 'misturador'); await sleep(1500); marca(s, 'alimentacao');
    const fs_ = page.locator('fieldset', { hasText: 'Alimentação na porta first' });
    await s.type(fs_.getByLabel(`Sólidos por tamanho e mineral: ${ROWS6[2]}, minério`), '22', { ms: 450 });
    await s.type(fs_.getByLabel(`Sólidos por tamanho e mineral: ${ROWS6[3]}, minério`), '13', { ms: 450 });
    await s.shot('L04-granulometria', 'Distribuição granulométrica da alimentação editada'); await sleep(1500);
  },
  async L05(s) { // simulação e resultados
    const { page } = s;
    await sleep(1500); marca(s, 'simular'); await simular(s);
    const t = await resultados(page);
    if (!/Reciclo convergido em 12 iterações/.test(t) || !/Carga circulante \(ciclone\): 249,6%/.test(t) || !/resíduo final 2\.2e-9 t\/h/.test(t)) throw new Error('convergência diverge: ' + t.slice(0, 300));
    await s.shot('L05-resultados', 'Resultados da simulação: 12 iterações, carga circulante 249,6%');
    await sleep(2500);
    for (const y of [300, 600, 900, 1300]) { await rolar(page, y); await sleep(2200); marca(s, 'scroll ' + y); }
    await page.getByText(/Convergência do reciclo/).scrollIntoViewIfNeeded(); await sleep(2500);
    await s.shot('L05-convergencia', 'Gráfico de convergência do reciclo');
    await rolar(page, 0); await sleep(1500);
  },
  async L06(s) { // diferentes processos: os três exemplos reais
    const { page } = s;
    const sel = page.getByLabel('Abrir exemplo');
    const abrir = async (kind) => { await s.move(...(await s.center(sel)), 700); await sel.selectOption(kind); await sleep(2200); };
    await sleep(1500); await simular(s); await s.shot('L06-moagem', 'Exemplo Moagem simulado'); await sleep(1800);
    await abrir('iron_ore'); marca(s, 'minerio de ferro'); await simular(s);
    let t = await resultados(page);
    if (!/Reciclo convergido em 7 iterações/.test(t) || !/Carga circulante \(peneira\): 59,4%/.test(t)) throw new Error('minério de ferro diverge: ' + t.slice(0, 300));
    await s.shot('L06-minerio', 'Exemplo Minério de ferro simulado'); await sleep(2500);
    await abrir('pelletizing'); marca(s, 'pelotamento'); await simular(s);
    t = await resultados(page);
    if (!/Reciclo convergido em 3 iterações/.test(t) || !/Carga circulante \(peneira\): 28,9%/.test(t)) throw new Error('pelotamento diverge: ' + t.slice(0, 300));
    await s.shot('L06-pelotamento', 'Exemplo Pelotamento simulado'); await sleep(2500);
  },
  async L07(s) { // cenários, exportação, salvar e reabrir
    const { page } = s;
    await sleep(1000); await simular(s);
    await s.click(page.getByRole('button', { name: 'Guardar cenário' })); await sleep(900); marca(s, 'guardado');
    await selecionar(s, 'ciclone');
    await s.type(page.getByLabel(/Tamanho de corte/), '100', { ms: 450 }); await sleep(500);
    await simular(s); marca(s, 'novo resultado');
    await page.getByText('Produtos por cenário').scrollIntoViewIfNeeded(); await sleep(1200);
    const t = await resultados(page);
    const a = linha(t, 'cenário 1 · ciclone · overflow'), b = linha(t, 'atual · ciclone · overflow');
    if (!a || !b || a[5] !== '106,7' || b[5] !== '88,5') throw new Error('cenários divergem: ' + a + ' / ' + b);
    const [x, y] = await s.center(page.getByRole('row', { name: /atual · ciclone · overflow/ }));
    await s.move(x - 250, y, 900); await s.shot('L07-comparacao', 'Produtos por cenário: P80 do overflow 106,7 -> 88,5 µm'); await sleep(2500);
    await rolar(page, 0);
    const dir = path.join(ROOT, 'originais', 'L07');
    const [dx] = await Promise.all([page.waitForEvent('download'), s.click(page.getByRole('button', { name: 'Excel', exact: true }))]);
    await dx.saveAs(path.join(dir, 'exportado.xlsx')); marca(s, 'excel'); await s.shot('L07-excel', 'Exportação Excel');
    const [dj] = await Promise.all([page.waitForEvent('download'), s.click(page.getByRole('button', { name: 'Salvar' }))]);
    await dj.saveAs(path.join(dir, 'salvo.json')); marca(s, 'salvo');
    await page.locator('input[type=file]').setInputFiles(path.join(dir, 'salvo.json')); await sleep(1800); marca(s, 'reaberto');
    await simular(s); await s.shot('L07-reaberto', 'Projeto reaberto e simulado de novo'); await sleep(1500);
  },
};
if (!cenas[cena]) throw new Error('cena? ' + Object.keys(cenas));
const s = await session(cena);
await cenas[cena](s);
console.log(await s.finish());
