// Reabre os projetos da aula 02 em sessão limpa, simula e confere números; testa Desfazer/Refazer e o botão de ajustar à tela.
import { chromium } from 'file:///D:/Repos/lemo-opuscar/node_modules/playwright-core/index.mjs';
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const esperado = { '02-inicial.json': [50, 75], '02-solucao.json': [30, 45], '02-exercicio-0_5.json': [50, 75] };
const b = await chromium.launch();
let falhas = 0;
const ok = (c, m) => { console.log(c ? 'OK   ' : 'FALHA', m); if (!c) falhas++; };
for (const [f, [s, a]] of Object.entries(esperado)) {
  const ctx = await b.newContext({ viewport: { width: 1920, height: 1080 } }); const p = await ctx.newPage();
  await p.goto('http://127.0.0.1:5173/'); await p.waitForSelector('.react-flow__node');
  await p.locator('input[type=file]').setInputFiles(`projetos/${f}`); await wait(700);
  await p.getByRole('button', { name: 'Simular' }).click(); await wait(1200);
  const t = await p.locator('section.results').innerText();
  const linha = t.split(String.fromCharCode(10)).find((l) => l.startsWith('splitter-1 · first (produto)'))?.split(String.fromCharCode(9)) ?? [];
  ok(linha[1] === `${s},00` && linha[2] === `${a},00`, `${f}: first = ${s} t/h sólidos, ${a} t/h água`);
  if (f === '02-solucao.json') {
    const frac = async () => { await p.getByTestId('rf__node-splitter-1').click({ position: { x: 20, y: 10 } }); return p.getByLabel(/Fração/).inputValue(); };
    ok((await frac()) === '0.3', 'solução abre com fração 0.3');
    await p.getByLabel(/Fração/).fill('0,5'); await wait(900);
    await p.getByRole('button', { name: 'Desfazer' }).click(); await wait(400);
    ok((await frac()) === '0.3', 'Desfazer devolve 0.3 (após ≥0,4 s)');
    ok(/Resultados desatualizados|Circuito aberto/.test(await p.locator('section.results').innerText()), 'painel de resultados presente após Desfazer');
    await p.getByRole('button', { name: 'Desfazer' }).click(); await wait(400);
    await p.getByRole('button', { name: 'Refazer' }).click(); await wait(400);
    console.log('     fração após Desfazer+Refazer:', await frac());
  }
  await ctx.close();
}
// botão de ajustar à tela
{
  const ctx = await b.newContext({ viewport: { width: 1920, height: 1080 } }); const p = await ctx.newPage();
  await p.goto('http://127.0.0.1:5173/'); await p.waitForSelector('.react-flow__node');
  const r = await p.locator('.react-flow__controls-fitview').getAttribute('aria-label');
  console.log('     controle de ajuste:', r);
  await ctx.close();
}
await b.close(); process.exit(falhas ? 1 : 0);
