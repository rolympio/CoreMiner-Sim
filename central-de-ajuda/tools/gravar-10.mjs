// Aula 10 — Salvar, reabrir e exportar.
import { session, ROOT } from './lib.mjs';
import { sleep, projeto, resultados, linha } from './passos.mjs';
import fs from 'node:fs';
import path from 'node:path';
const s = await session('10');
const { page } = s;
const dir = path.join(ROOT, 'originais', '10');
const baixar = async (nome, arquivo) => {
  const [dl] = await Promise.all([page.waitForEvent('download'), s.click(page.getByRole('button', { name: nome, exact: true }))]);
  await dl.saveAs(path.join(dir, arquivo));
  return dl.suggestedFilename();
};
await s.say('s01', async () => {
  await page.getByLabel('Arquivo de projeto').setInputFiles(projeto('02-solucao.json'));
  await sleep(1200);
  await s.click(page.getByRole('button', { name: 'Simular' })); await sleep(1500);
  const nome = await baixar('Salvar', 'salvo.json');
  const j = JSON.parse(fs.readFileSync(path.join(dir, 'salvo.json'), 'utf8'));
  const chaves = Object.keys(j).sort().join(',');
  if (chaves !== 'apertures_um,connections,feeds,format_version,measurements,name,species,units') throw new Error('chaves do JSON: ' + chaves);
  if (!j.units.every((u) => u.position && u.params)) throw new Error('unidades sem posição/parâmetros');
  await s.shot('10-salvo', 'Salvar baixa o JSON do projeto: ' + nome);
});
await s.say('s02', async () => {
  await page.reload(); await page.waitForSelector('.react-flow__node'); await sleep(900);
  await s.click(page.getByRole('button', { name: 'Abrir', exact: true }).first(), { after: 300 }).catch(() => {});
  await page.getByLabel('Arquivo de projeto').setInputFiles(path.join(dir, 'salvo.json')); // o seletor do sistema não aparece na gravação
  await sleep(1300);
  if (!/Mistura e divisão/.test(await page.locator('header span').innerText())) throw new Error('projeto não reabriu');
  await s.shot('10-reaberto', 'Arquivo reaberto: projeto de volta, sem resultados');
  await s.click(page.getByRole('button', { name: 'Simular' })); await sleep(1600);
  const t = await resultados(page);
  const a = linha(t, 'splitter-1 · first (produto)'), b = linha(t, 'splitter-1 · second (produto)');
  if (a[1] !== '30,00' || b[1] !== '70,00') throw new Error('números diferem após reabrir');
  await s.shot('10-resultados-iguais', 'Resultados iguais após reabrir e simular');
});
await s.say('s03', async () => {
  const f = await baixar('Excel', 'exportado.xlsx');
  console.log('Excel:', f);
  await s.shot('10-excel', 'Botão Excel clicado: o navegador baixa a planilha');
});
await s.say('s04', async () => {
  const f = await baixar('CSV', 'exportado.csv');
  console.log('CSV:', f);
  await s.shot('10-csv', 'Botão CSV clicado: o navegador baixa o arquivo de texto');
});
await s.say('s05', async () => { await sleep(1500); await s.shot('10-fim', 'Resumo'); });
console.log(await s.finish());
