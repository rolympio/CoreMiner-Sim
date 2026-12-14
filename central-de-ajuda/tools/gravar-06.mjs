// Aula 06 — Interpretar resultados.
import { session } from './lib.mjs';
import { sleep, selecionar, resultados, linha } from './passos.mjs';
const s = await session('06');
const { page } = s;
const ver = async (loc, ms = 900) => { await loc.scrollIntoViewIfNeeded(); await sleep(ms); };

await s.say('s01', async () => {
  await sleep(1200);
  await s.click(page.getByRole('button', { name: 'Simular' }));
  await sleep(1800);
  const t = await resultados(page);
  if (!/Reciclo convergido em 12 iterações\. Erro de balanço global: 2\.2e-9 t\/h\. Carga circulante \(ciclone\): 249,6%/.test(t)) throw new Error('cabeçalho diverge');
  await s.move(...(await s.center(page.getByText(/Reciclo convergido em 12/))), 900);
  await s.shot('06-cabecalho', 'Primeira linha dos resultados: iterações, erro de balanço e carga circulante');
});
await s.say('s02', async () => {
  const row = page.getByRole('row', { name: /ciclone · overflow \(produto\)/ });
  const c = (await row.innerText()).split('\t');
  if (c[1] !== '100,00' || c[5] !== '106,7') throw new Error('linha diverge: ' + c);
  const [x, y] = await s.center(row);
  await s.move(x - 300, y, 900); await sleep(600); await s.move(x + 350, y, 1800);
  await s.shot('06-tabela', 'Tabela de correntes: overflow do ciclone');
});
await s.say('s03', async () => {
  await s.click(page.getByLabel('ciclone · underflow'));
  await s.shot('06-passante', 'Gráfico de passante acumulado com overflow e underflow do ciclone');
  await sleep(1500);
  await ver(page.getByText('Equipamentos: indicadores e erro de balanço'), 1500);
  const t = await resultados(page);
  if (!/ciclone · d50 efetivo \(µm\)\t102,9/.test(t)) throw new Error('indicador diverge');
  await s.shot('06-indicadores', 'Indicadores por equipamento: d50 efetivo do ciclone e erros de balanço');
});
await s.say('s04', async () => {
  await selecionar(s, 'ciclone');
  await s.type(page.getByLabel(/Tamanho de corte/), '100', { ms: 450 });
  await sleep(600);
  if (!/Resultados desatualizados/.test(await resultados(page))) throw new Error('faltou aviso de desatualizado');
  await s.shot('06-desatualizado', 'Aviso de resultados desatualizados após alterar o d50c');
});
await s.say('s05', async () => {
  await s.click(page.getByRole('button', { name: 'Simular' }));
  await sleep(1800);
  const t = await resultados(page);
  if (!/Carga circulante \(ciclone\): 288,1%/.test(t) || linha(t, 'ciclone · overflow (produto)')[5] !== '88,5' || !/Ainda com valores de exemplo: moinho\./.test(t)) throw new Error('resultado após d50c=100 diverge');
  await page.getByLabel('Resultados', { exact: true }).evaluate((e) => e.scrollTo(0, 0));
  await s.shot('06-novo-resultado', 'Após simular de novo: carga circulante 288,1% e P80 do overflow 88,5 µm');
});
await s.say('s06', async () => {
  await ver(page.getByText(/Convergência do reciclo/), 1200);
  await s.shot('06-convergencia', 'Gráfico de convergência do reciclo');
});
console.log(await s.finish());
