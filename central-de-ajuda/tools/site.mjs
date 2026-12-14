// Gera dist/ (site estático) a partir de fonte/. Uso: node tools/site.mjs
import fs from 'node:fs';
import path from 'node:path';
import { execSync } from 'node:child_process';
import { ROOT } from './lib.mjs';

const DIST = path.join(ROOT, 'dist');
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const slug = (s) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
const fmt = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
let commit = 'desconhecido';
try { commit = execSync('git rev-parse --short HEAD', { cwd: ROOT }).toString().trim(); } catch {}
const BUILD_DATE = '2026-12-12';

// ---------- Markdown mínimo (o que as aulas usam) ----------
function inline(s, ctx) {
  s = esc(s);
  s = s.replace(/!\[([^\]]*)\]\(([^\s)]+)(?:\s+&quot;([^&]*)&quot;)?\)/g, (_, alt, name, cap) => {
    const src = `${ctx.root}media/${ctx.id}/${name}.webp`;
    return `<figure class="shot"><a href="${src}" class="zoom" data-caption="${cap ?? alt}"><img loading="lazy" src="${src}" width="1920" height="1080" alt="${alt}. ${cap ?? ''}"></a><figcaption>${cap ?? alt} <span class="ampliar">(clique para ampliar)</span></figcaption></figure>`;
  });
  s = s.replace(/\[([^\]]+)\]\(t:(\w+)\)/g, (_, text, id) => `<a href="#video" class="seek" data-chapter="${id}">${text}</a>`);
  s = s.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2">$1</a>');
  s = s.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>').replace(/\*([^*]+)\*/g, '<em>$1</em>').replace(/`([^`]+)`/g, '<code>$1</code>');
  return s;
}
function md(src, ctx) {
  const lines = src.split('\n');
  const out = [];
  const heads = [];
  let i = 0;
  while (i < lines.length) {
    const l = lines[i];
    if (!l.trim()) { i++; continue; }
    let m;
    if ((m = l.match(/^(#{2,3}) (.+)/))) {
      const id = slug(m[2]);
      if (m[1] === '##') heads.push([id, m[2]]);
      out.push(`<h${m[1].length} id="${id}">${inline(m[2], ctx)}</h${m[1].length}>`); i++; continue;
    }
    if (l.startsWith('{{video}}')) { out.push('{{video}}'); i++; continue; }
    if (l.startsWith('|')) {
      const rows = []; while (i < lines.length && lines[i].startsWith('|')) rows.push(lines[i++]);
      const cells = (r) => r.replace(/^\||\|$/g, '').split('|').map((c) => c.trim());
      const head = cells(rows[0]);
      out.push(`<div class="tabela"><table><thead><tr>${head.map((c) => `<th scope="col">${inline(c, ctx)}</th>`).join('')}</tr></thead><tbody>${rows.slice(2).map((r) => `<tr>${cells(r).map((c, k) => (k ? `<td>${inline(c, ctx)}</td>` : `<th scope="row">${inline(c, ctx)}</th>`)).join('')}</tr>`).join('')}</tbody></table></div>`);
      continue;
    }
    if (l.startsWith('> ')) { const q = []; while (i < lines.length && lines[i].startsWith('> ')) q.push(lines[i++].slice(2)); out.push(`<blockquote class="aviso">${inline(q.join(' '), ctx)}</blockquote>`); continue; }
    if ((m = l.match(/^(\d+)\. /))) {
      out.push(`<ol start="${m[1]}">`);
      while (i < lines.length && (m = lines[i].match(/^(\d+)\. (.*)/))) { out.push(`<li>${inline(m[2], ctx)}</li>`); i++; }
      out.push('</ol>'); continue;
    }
    if (l.startsWith('- ')) { out.push('<ul>'); while (i < lines.length && lines[i].startsWith('- ')) out.push(`<li>${inline(lines[i++].slice(2), ctx)}</li>`); out.push('</ul>'); continue; }
    const p = []; while (i < lines.length && lines[i].trim() && !/^(#{2,3} |\||> |\d+\. |- )/.test(lines[i])) p.push(lines[i++]);
    const html = inline(p.join(' '), ctx);
    out.push(html.startsWith('<figure') ? html : `<p>${html}</p>`);
  }
  return { html: out.join('\n'), heads };
}

// ---------- Layout ----------
const NAV = [['index.html', 'Início'], ['aulas/index.html', 'Aulas'], ['catalogo/index.html', 'Catálogo'], ['diagnostico/index.html', 'Diagnóstico'], ['glossario/index.html', 'Glossário']];
function page({ title, root, body, aside = '', crumbs = [], desc = '' }) {
  const nav = NAV.map(([h, t]) => `<a href="${root}${h}">${t}</a>`).join('');
  const trail = crumbs.length ? `<nav class="trilha" aria-label="Trilha de navegação"><ol>${[['Início', root + 'index.html'], ...crumbs].map(([t, h], k, a) => `<li>${k < a.length - 1 ? `<a href="${h}">${t}</a>` : `<span aria-current="page">${t}</span>`}</li>`).join('')}</ol></nav>` : '';
  return `<!doctype html>
<html lang="pt-BR" data-root="${root}">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)} · Central de Ajuda do CoreMiner Sim</title>
<meta name="description" content="${esc(desc || title)}">
<link rel="icon" href="${root}assets/favicon.ico">
<link rel="stylesheet" href="${root}assets/style.css">
</head>
<body>
<a class="pular" href="#conteudo">Pular para o conteúdo</a>
<header class="topo"><div class="topo-in">
<a class="marca" href="${root}index.html"><img src="${root}assets/favicon.ico" alt="" width="28" height="28"> <span>CoreMiner Sim <small>Central de Ajuda</small></span></a>
<nav class="menu" aria-label="Principal">${nav}</nav>
<form class="busca" role="search" action="#" onsubmit="return false"><label class="so-leitor" for="q">Buscar na ajuda</label><input id="q" type="search" placeholder="Buscar (ex.: divisor, passante)" autocomplete="off"><ul id="resultados" class="resultados" hidden></ul></form>
</div></header>
<div class="corpo${aside ? ' com-toc' : ''}">
${aside}
<main id="conteudo" tabindex="-1">${trail}${body}</main>
</div>
<footer class="rodape"><p>Central de ajuda gerada em ${BUILD_DATE} sobre a versão <code>${commit}</code> do CoreMiner Sim (repositório local; este commit ainda não foi publicado no GitHub). Os parâmetros dos exemplos são didáticos: <strong>não são validação em planta</strong>.</p><p><a href="#" onclick="window.print();return false">Imprimir esta página</a></p></footer>
<dialog id="lightbox" aria-label="Imagem ampliada"><form method="dialog"><button class="fechar" aria-label="Fechar imagem">Fechar ✕</button></form><img alt=""><p></p></dialog>
<script src="${root}assets/app.js" defer></script>
</body></html>`;
}

// ---------- Aulas ----------
function parseLesson(file) {
  const raw = fs.readFileSync(file, 'utf8').replaceAll('\r\n', '\n');
  const m = raw.match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
  return { meta: JSON.parse(m[1]), body: m[2] };
}
function player(id, cap) {
  const t = cap.chapters.map((c) => `<li><button type="button" class="cap" data-t="${c.t0.toFixed(2)}"><span class="tempo">${fmt(c.t0)}</span> ${esc(c.text.split(/[.:]/)[0])}</button></li>`).join('');
  const transcript = cap.chapters.map((c) => `<p><button type="button" class="cap" data-t="${c.t0.toFixed(2)}"><span class="tempo">[${fmt(c.t0)}]</span></button> ${esc(c.text)}</p>`).join('');
  return `<section class="video" id="video" aria-label="Vídeo da aula">
<video controls preload="none" playsinline poster="../../media/${id}/capa.webp" width="1920" height="1080" data-chapters='${JSON.stringify(cap.chapters.map(({ id: k, t0 }) => ({ id: k, t0 })))}'>
<source src="../../media/${id}/video.mp4" type="video/mp4"><track kind="captions" src="../../media/${id}/legendas.vtt" srclang="pt-BR" label="Português (Brasil)" default>
Seu navegador não reproduz vídeo. <a href="../../media/${id}/video.mp4">Baixar o vídeo</a>.</video>
<details class="caps" open><summary>Capítulos</summary><ol>${t}</ol></details>
<details class="transcricao"><summary>Transcrição com marcações de tempo</summary>${transcript}</details>
<p class="nota-video">Gravação real do aplicativo em execução. A narração é sintética (voz gerada).</p></section>`;
}
function buildLesson(file, lessons) {
  const { meta, body } = parseLesson(file);
  const id = meta.id;
  const root = '../../';
  const capFile = path.join(ROOT, 'midia', id, 'capitulos.json');
  const hasMedia = fs.existsSync(capFile);
  const cap = hasMedia ? JSON.parse(fs.readFileSync(capFile, 'utf8')) : null;
  const { html, heads } = md(body, { id, root });
  const vid = cap ? player(id, cap) : '<p class="rascunho"><strong>Vídeo pendente.</strong> Esta aula ainda não foi gravada.</p>';
  const downloads = (meta.arquivos ?? []).length ? `<section class="downloads" aria-label="Arquivos da aula"><h2 id="arquivos">Arquivos para baixar</h2><ul>${meta.arquivos.map(([f, d]) => `<li><a href="${root}projetos/${f}" download>${f}</a> — ${esc(d)}</li>`).join('')}</ul></section>` : '';
  const prev = lessons.find((l) => l.id === meta.anterior), next = lessons.find((l) => l.id === meta.proxima);
  const pn = `<nav class="proxima" aria-label="Aulas vizinhas">${prev ? `<a href="../${prev.id}/index.html">← Aula ${prev.id}: ${esc(prev.titulo)}</a>` : '<span></span>'}${next ? `<a href="../${next.id}/index.html">Próxima: aula ${next.id} — ${esc(next.titulo)} →</a>` : '<span></span>'}</nav>`;
  const toc = `<aside class="toc" aria-label="Nesta página"><h2>Nesta página</h2><ol>${[['video', 'Vídeo'], ...heads, ['arquivos', 'Arquivos']].map(([h, t]) => `<li><a href="#${h}">${esc(t)}</a></li>`).join('')}</ol></aside>`;
  const bodyHtml = `<article><p class="selo">Aula ${id} · ${meta.duracao}${cap ? '' : ' · rascunho'}</p><h1>${esc(meta.titulo)}</h1><p class="resumo">${esc(meta.resumo)}</p>${html.replace('{{video}}', vid)}${downloads}${pn}</article>`;
  const out = path.join(DIST, 'aulas', id);
  fs.mkdirSync(out, { recursive: true });
  fs.writeFileSync(path.join(out, 'index.html'), page({ title: `Aula ${id}: ${meta.titulo}`, root, body: bodyHtml, aside: toc, crumbs: [['Aulas', '../index.html'], [`Aula ${id}`, '']], desc: meta.resumo }));
  const text = body.replace(/!\[[^\]]*\]\([^)]*\)/g, '').replace(/[#*`|>\[\]]/g, ' ').replace(/\(t:\w+\)/g, '');
  return { url: `aulas/${id}/index.html`, title: `Aula ${id}: ${meta.titulo}`, tags: meta.tags, text: `${meta.resumo} ${text} ${cap ? cap.chapters.map((c) => c.text).join(' ') : ''}` };
}

// ---------- Páginas simples ----------
function simple(dir, title, bodyHtml, desc) {
  const out = path.join(DIST, dir);
  fs.mkdirSync(out, { recursive: true });
  fs.writeFileSync(path.join(out, 'index.html'), page({ title, root: '../', body: bodyHtml, crumbs: [[title, '']], desc }));
  return { url: `${dir}/index.html`, title, tags: [], text: bodyHtml.replace(/<[^>]+>/g, ' ') };
}

// ---------- Build ----------
fs.rmSync(DIST, { recursive: true, force: true });
fs.mkdirSync(path.join(DIST, 'assets'), { recursive: true });
for (const f of fs.readdirSync(path.join(ROOT, 'site'))) fs.copyFileSync(path.join(ROOT, 'site', f), path.join(DIST, 'assets', f));
fs.copyFileSync(path.join(ROOT, '..', 'web', 'public', 'favicon.ico'), path.join(DIST, 'assets', 'favicon.ico'));
fs.cpSync(path.join(ROOT, 'projetos'), path.join(DIST, 'projetos'), { recursive: true });
for (const id of fs.readdirSync(path.join(ROOT, 'midia'))) fs.cpSync(path.join(ROOT, 'midia', id), path.join(DIST, 'media', id), { recursive: true });

const files = fs.readdirSync(path.join(ROOT, 'fonte', 'aulas')).filter((f) => f.endsWith('.md')).sort();
const lessons = files.map((f) => parseLesson(path.join(ROOT, 'fonte', 'aulas', f)).meta);
const index = files.map((f) => buildLesson(path.join(ROOT, 'fonte', 'aulas', f), lessons));

const allTags = [...new Set(lessons.flatMap((l) => l.tags))].sort();
const cards = lessons.map((l) => `<li class="card" data-tags="${l.tags.join(' ')}"><a href="aulas/${l.id}/index.html"><span class="selo">Aula ${l.id} · ${l.duracao}</span><strong>${esc(l.titulo)}</strong><span>${esc(l.resumo)}</span></a></li>`).join('');
const home = `<section class="hero"><h1>Central de Ajuda do CoreMiner Sim</h1><p>Aprenda a montar, simular e conferir circuitos de processamento mineral, passo a passo, com vídeo e exercícios reproduzíveis.</p></section>
<section aria-label="Comece por aqui"><h2>Comece por aqui</h2><ul class="destaques">
<li><a href="aulas/01/index.html"><strong>Minha primeira simulação</strong><span>Abra um exemplo, simule e leia as correntes.</span></a></li>
<li><a href="aulas/02/index.html"><strong>Criar um fluxograma</strong><span>Insira blocos, ligue portas e preencha alimentações.</span></a></li>
<li><a href="aulas/03/index.html"><strong>Configurar equipamentos</strong><span>Projeto, malha de peneiras, espécies e parâmetros.</span></a></li></ul></section>
<section aria-label="Todas as aulas"><h2>Aulas</h2><div class="filtros" role="group" aria-label="Filtrar por assunto"><button type="button" class="filtro" aria-pressed="true" data-tag="">Todas</button>${allTags.map((t) => `<button type="button" class="filtro" aria-pressed="false" data-tag="${t}">${t}</button>`).join('')}</div><ul class="cards" id="cards">${cards}</ul></section>
<section><h2>Consulta rápida</h2><ul><li><a href="catalogo/index.html">Catálogo de equipamentos</a></li><li><a href="diagnostico/index.html">Solução de problemas</a></li><li><a href="glossario/index.html">Glossário</a></li></ul></section>`;
fs.writeFileSync(path.join(DIST, 'index.html'), page({ title: 'Início', root: '', body: home, desc: 'Manual e videoaulas do CoreMiner Sim' }));
index.push({ url: 'index.html', title: 'Início', tags: [], text: 'minha primeira simulação criar um fluxograma configurar equipamentos' });
fs.mkdirSync(path.join(DIST, 'aulas'), { recursive: true });
fs.writeFileSync(path.join(DIST, 'aulas', 'index.html'), page({ title: 'Aulas', root: '../', crumbs: [['Aulas', '']], body: `<h1>Aulas</h1><ul class="cards">${lessons.map((l) => `<li class="card"><a href="${l.id}/index.html"><span class="selo">Aula ${l.id} · ${l.duracao}</span><strong>${esc(l.titulo)}</strong><span>${esc(l.resumo)}</span></a></li>`).join('')}</ul>` }));

// páginas de consulta (conteúdo em fonte/paginas/*.html, já revisado)
for (const [dir, title] of [['catalogo', 'Catálogo'], ['diagnostico', 'Diagnóstico'], ['glossario', 'Glossário']]) {
  const f = path.join(ROOT, 'fonte', 'paginas', `${dir}.html`);
  index.push(simple(dir, title, fs.existsSync(f) ? fs.readFileSync(f, 'utf8') : `<h1>${title}</h1><p class="rascunho">Em produção.</p>`, title));
}
fs.writeFileSync(path.join(DIST, 'assets', 'busca.json'), JSON.stringify(index));
console.log('dist/ gerado:', index.length, 'páginas indexadas; commit', commit);
