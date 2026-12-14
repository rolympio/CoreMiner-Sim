// Gera fonte/paginas/catalogo.html a partir de /api/equipment (dados reais do núcleo). Uso: node tools/catalogo.mjs
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './lib.mjs';
const types = await (await fetch('http://127.0.0.1:8000/api/equipment')).json();
const GROUPS = [['Britagem e moagem', ['comminution.', 'grinding.ball', 'grinding.rod', 'grinding.sag', 'grinding.vertical']], ['Classificação', ['classification.', 'grinding.partition', 'grinding.plitt']], ['Concentração', ['concentration.', 'beneficiation.']], ['Desaguamento', ['dewatering.']], ['Pelotização', ['pelletizing.']], ['Fluxo e personalizados', ['core.', 'custom.']]];
const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const slug = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-');
const range = (p) => { const lo = p.minimum ?? p.exclusiveMinimum, hi = p.maximum ?? p.exclusiveMaximum; return lo === undefined && hi === undefined ? '—' : `${lo !== undefined ? (p.exclusiveMinimum !== undefined ? '> ' : '≥ ') + lo : ''}${lo !== undefined && hi !== undefined ? '; ' : ''}${hi !== undefined ? (p.exclusiveMaximum !== undefined ? '< ' : '≤ ') + hi : ''}`; };
let html = `<h1>Catálogo de equipamentos</h1>
<p>Lista gerada diretamente do núcleo de cálculo (<code>/api/equipment</code>) na versão usada por esta ajuda: nome, identificador (<code>type_id</code>), portas e parâmetros com unidade, faixa válida e valor padrão. Todos os equipamentos abaixo aparecem na paleta <strong>Equipamentos</strong> do aplicativo. Modelos próprios (arquivos <code>.py</code> na pasta de modelos) aparecem em “Meus modelos” e ficam na seção avançada.</p>
`;
const used = new Set();
html += '<nav aria-label="Famílias"><ul>' + GROUPS.map(([t, p]) => `<li><a href="#${slug(t)}">${t}</a></li>`).join('') + '</ul></nav>';
for (const [title, prefixes] of GROUPS) {
  const list = types.filter((t) => prefixes.some((p) => t.type.startsWith(p)) && !used.has(t.type));
  list.forEach((t) => used.add(t.type));
  html += `<h2 id="${slug(title)}">${title} (${list.length})</h2>`;
  for (const t of list) {
    const props = Object.entries(t.params_schema?.properties ?? {});
    html += `<section class="equip" id="${slug(t.type)}"><h3>${esc(t.name)} <code>${esc(t.type)}</code></h3>
<p><strong>Entradas:</strong> ${t.inputs.map((x) => `<code>${esc(x)}</code>`).join(', ') || '—'} · <strong>Saídas:</strong> ${t.outputs.map((x) => `<code>${esc(x)}</code>`).join(', ') || '—'}</p>`;
    html += props.length ? `<div class="tabela"><table><thead><tr><th scope="col">Parâmetro</th><th scope="col">Unidade</th><th scope="col">Faixa válida</th><th scope="col">Padrão</th><th scope="col">O que faz</th></tr></thead><tbody>${props.map(([k, p]) => `<tr><th scope="row">${esc(p.description?.split(/[.(:]/)[0] || p.title || k)}<br><code>${esc(k)}</code></th><td>${esc(p.unit ?? '—')}</td><td>${esc(range(p))}</td><td>${esc(Array.isArray(p.default) ? '[…]' : p.default ?? '—')}</td><td>${esc(p.description ?? '')}</td></tr>`).join('')}</tbody></table></div>` : '<p>Sem parâmetros editáveis.</p>';
    html += '</section>';
  }
}
const rest = types.filter((t) => !used.has(t.type));
if (rest.length) html += `<h2 id="outros">Outros (${rest.length})</h2><ul>${rest.map((t) => `<li>${esc(t.name)} <code>${esc(t.type)}</code></li>`).join('')}</ul>`;
fs.writeFileSync(path.join(ROOT, 'fonte', 'paginas', 'catalogo.html'), html);
console.log(types.length, 'equipamentos;', used.size, 'agrupados;', rest.length, 'sem grupo');
