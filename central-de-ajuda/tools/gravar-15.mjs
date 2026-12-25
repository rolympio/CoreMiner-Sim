// Aula 15 — Estudo de planta: energia e custos do circuito (aba Plant Economics).
import { session } from './lib.mjs';
import { sleep } from './passos.mjs';

const s = await session('15');
const { page } = s;
const botao = (nome) => page.getByRole('button', { name: nome, exact: true });

await s.say('s01', async () => {
  const sel = page.getByLabel('Abrir exemplo');
  await s.click(sel);
  await sel.selectOption('iron_ore');
  await sleep(1500);
  await s.click(page.getByRole('tab', { name: 'Plant Economics' }));
  await sleep(800);
  await s.shot('15-aba', 'Aba Plant Economics aberta com o exemplo de minério de ferro');
});

await s.say('s02', async () => {
  await s.type(page.getByLabel(/Vazão nominal/), '300');
  await s.type(page.getByLabel(/Horas efetivas/), '7000');
  await s.type(page.getByLabel(/Eficiência do acionamento/), '0.95');
  await s.type(page.getByLabel(/^Moeda/), 'BRL');
  await s.shot('15-campos', 'Vazão, horas, eficiência e moeda preenchidas');
});

await s.say('s03', async () => {
  await s.type(page.getByLabel(/Campos adicionais/), '{"bond_wi_kwh_t": {"britador": 12, "moinho": 14}}');
  await s.shot('15-json', 'Índices de trabalho de Bond informados no campo adicional (hipóteses didáticas)');
});

let resultado = '';
await s.say('s04', async () => {
  await s.click(botao('Calcular'));
  await page.getByRole('region', { name: 'Resultado do estudo' }).waitFor();
  await sleep(700);
  resultado = await page.getByRole('region', { name: 'Resultado do estudo' }).innerText();
  if (!/31,75/.test(resultado) || !/15,12/.test(resultado) || !/4\.536/.test(resultado)) {
    throw new Error('resultado diverge do roteiro: ' + resultado);
  }
  if (!/Necessitam cotação: britador, moinho/.test(resultado)) throw new Error('lacuna de preço ausente: ' + resultado);
  await s.shot('15-resultado', 'Energia, demanda e itens que necessitam cotação');
});
console.log('RESULTADO:', resultado.replace(/\n+/g, ' | '));

await s.say('s05', async () => {
  const [download] = await Promise.all([page.waitForEvent('download'), s.click(botao('Baixar planilha (.xlsx)'))]);
  console.log('PLANILHA:', download.suggestedFilename());
  await sleep(500);
  await s.click(botao('Copiar prompt (aba 39)'));
  await page.getByText('Prompt da aba 39 copiado.').waitFor();
  await s.shot('15-prompt-copiado', 'Planilha baixada e prompt da aba 39 copiado');
});
console.log(await s.finish());
