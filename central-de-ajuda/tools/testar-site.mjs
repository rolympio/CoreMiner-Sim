// Testa o site servido sob /ajuda/central/ (sem o simulador): navegação, busca, filtros, vídeo, legendas, links, mobile.
import { chromium } from 'file:///D:/Repos/lemo-opuscar/node_modules/playwright-core/index.mjs';
import { servir } from './servir.mjs';
import fs from 'node:fs';
import path from 'node:path';
import { ROOT } from './lib.mjs';
const srv = servir(8099);
const AULAS = fs.readdirSync(path.join(ROOT, 'fonte', 'aulas')).filter((f) => f.endsWith('.md')).map((f) => f.slice(0, 2)).sort();
const NL = String.fromCharCode(10);
const meta = (id) => { const raw = fs.readFileSync(path.join(ROOT, 'fonte', 'aulas', id + '.md'), 'utf8').replaceAll('\r\n', NL); return JSON.parse(raw.slice(4, raw.indexOf(NL + '---' + NL, 4))); };
const comTag = (tag) => AULAS.filter((id) => meta(id).tags.includes(tag)).length;
const B = 'http://127.0.0.1:8099/ajuda/central/';
let falhas = 0;
const ok = (c, m) => { console.log(c ? 'OK   ' : 'FALHA', m); if (!c) falhas++; };
const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } });
const p = await ctx.newPage();
const errs = []; const ext = [];
p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => m.type() === 'error' && errs.push(m.text()));
p.on('request', (r) => { const u = r.url(); if (!u.startsWith('http://127.0.0.1:8099/')) ext.push(u); if (/:(8000|5173)\//.test(u)) ext.push('SIMULADOR ' + u); });
p.on('response', (r) => { if (r.status() >= 400) errs.push(r.status() + ' ' + r.url()); });

await p.goto(B); ok((await p.title()).includes('Central de Ajuda'), 'início carrega sob subdiretório');
ok((await p.locator('.destaques li').count()) === 3 && (await p.locator('#cards .card').count()) === AULAS.length, 'três destaques na página inicial');
// busca tolerante a acentos
await p.fill('#q', 'simulacao'); await p.waitForSelector('#resultados:not([hidden])');
ok((await p.locator('#resultados a').allInnerTexts()).some((t) => /Primeira simulação/.test(t)), 'busca "simulacao" (sem acento) encontra "Primeira simulação"');
await p.fill('#q', 'divisor'); await p.waitForTimeout(300);
ok((await p.locator('#resultados a').first().innerText()).length > 0 && /aulas\/02/.test(await p.locator('#resultados a').first().getAttribute('href')), 'busca "divisor" leva à aula 02 primeiro');
await p.fill('#q', 'PASSANTE'); await p.waitForTimeout(300);
ok((await p.locator('#resultados a').allInnerTexts()).some((t) => /Glossário/.test(t)), 'busca "PASSANTE" (caixa alta) encontra o Glossário');
await p.keyboard.press('Escape');
// filtros
await p.click('.filtro[data-tag="balanço"]'); ok((await p.locator('#cards .card:visible').count()) === comTag('balanço'), `filtro "balanço" mostra ${comTag('balanço')} aula(s)`);
await p.click('.filtro[data-tag=""]'); ok((await p.locator('#cards .card:visible').count()) === AULAS.length, `filtro "Todas" mostra ${AULAS.length} aulas`);
// aula 02: vídeo, legenda, capítulos, galeria
await p.goto(B + 'aulas/02/index.html');
ok((await p.locator('video source').getAttribute('src')).includes('media/02/video.mp4'), 'player aponta para caminho relativo');
ok((await p.locator('video').getAttribute('preload')) === 'none' && !(await p.locator('video').getAttribute('autoplay')), 'vídeo sob demanda e sem reprodução automática');
await p.locator('.caps button.cap').nth(3).click(); await p.waitForTimeout(6000);
const t = await p.evaluate(() => { const v = document.querySelector('video'); return [v.currentTime, v.paused, v.readyState, v.textTracks.length]; });
const esperado = await p.locator('.caps button.cap').nth(3).getAttribute('data-t');
ok(Math.abs(t[0] - esperado) < 4 && t[2] >= 2, `capítulo 4 posiciona o vídeo (esperado ${esperado}s, obtido ${t[0].toFixed(1)}s, readyState=${t[2]})`);
ok(t[3] >= 1, 'faixa de legendas WebVTT carregada');
const range = await p.evaluate(async () => (await fetch('../../media/02/video.mp4', { headers: { Range: 'bytes=0-99' } })).status);
ok(range === 206, 'servidor responde Range 206 para o MP4');
await p.locator('a.seek').first().click(); await p.waitForTimeout(500);
ok((await p.evaluate(() => document.querySelector('video').currentTime)) > 5, 'link "ver no vídeo" salta ao instante do capítulo');
await p.evaluate(() => document.querySelector('video').pause());
await p.locator('a.zoom').first().scrollIntoViewIfNeeded(); await p.locator('a.zoom').first().click();
ok(await p.evaluate(() => document.getElementById('lightbox').open), 'galeria ampliável abre'); await p.keyboard.press('Escape');
ok(!(await p.evaluate(() => document.getElementById('lightbox').open)), 'Esc fecha a galeria');
// teclado: pular para o conteúdo
await p.goto(B); await p.keyboard.press('Tab'); ok((await p.evaluate(() => document.activeElement.className)) === 'pular', 'primeiro Tab foca "Pular para o conteúdo"');
// todas as imagens e links internos
const urls = new Set(); const pages = ['index.html', 'aulas/index.html', ...AULAS.map((id) => `aulas/${id}/index.html`), 'catalogo/index.html', 'diagnostico/index.html', 'glossario/index.html'];
let quebrados = [];
for (const pg of pages) {
  await p.goto(B + pg);
  const info = await p.evaluate(() => ({ imgs: [...document.images].map((i) => [i.currentSrc || i.src, i.complete && i.naturalWidth > 0, i.alt]), links: [...document.querySelectorAll('a[href]')].map((a) => a.href) }));
  await p.evaluate(() => document.querySelectorAll('img[loading=lazy]').forEach((i) => (i.loading = 'eager')));
  await p.waitForTimeout(400);
  const imgs = await p.evaluate(() => [...document.images].filter((i) => !i.closest('dialog')).map((i) => [i.src, i.complete && i.naturalWidth > 0, i.alt]));
  imgs.filter((i) => !i[1]).forEach((i) => quebrados.push(pg + ' img ' + i[0]));
  imgs.filter((i) => !i[2] && !i[0].includes('favicon')).forEach((i) => quebrados.push(pg + ' sem alt ' + i[0]));
  info.links.filter((l) => l.startsWith('http://127.0.0.1:8099/')).forEach((l) => urls.add(l.split('#')[0]));
}
for (const u of urls) { const r = await fetch(u); if (!r.ok) quebrados.push(`${r.status} ${u}`); }
ok(quebrados.length === 0, `imagens e ${urls.size} links internos válidos` + (quebrados.length ? ': ' + quebrados.slice(0, 5).join(' | ') : ''));
// mobile
const m = await b.newContext({ viewport: { width: 390, height: 800 }, isMobile: true, hasTouch: true }); const mp = await m.newPage();
for (const pg of ['index.html', 'aulas/02/index.html', 'catalogo/index.html']) {
  await mp.goto(B + pg); await mp.waitForTimeout(300);
  const over = await mp.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  ok(over <= 1, `mobile sem rolagem horizontal em ${pg} (excesso ${over}px)`);
}
// independente do simulador e sem rede externa
ok(!ext.some((u) => u.startsWith('SIMULADOR')), 'nenhuma requisição ao simulador (8000/5173)');
ok(ext.filter((u) => !u.startsWith('SIMULADOR')).length === 0, 'nenhuma requisição externa: ' + ext.slice(0, 3).join(','));
ok(errs.length === 0, 'sem erros de console/HTTP' + (errs.length ? ': ' + errs.slice(0, 4).join(' | ') : ''));
// texto proibido e endereços locais nos arquivos publicados
const bad = [];
(function walk(d) { for (const f of fs.readdirSync(d, { withFileTypes: true })) { const fp = path.join(d, f.name); if (f.isDirectory()) walk(fp); else if (/\.(html|js|css|json|vtt)$/.test(f.name)) { const s = fs.readFileSync(fp, 'utf8'); if (/modsim|schneiderclaudio|C:\\Users|rolym/i.test(s.replace(/rolympio(\.github\.io)?\/CoreMiner-Sim/g, ''))) bad.push(fp); if (/(?:src|href)="https?:\/\/(?:127|localhost)/.test(s)) bad.push('local:' + fp); } } })(path.join(ROOT, 'dist'));
ok(bad.length === 0, 'dist sem "modsim", caminhos privados ou dependência de endereço local' + (bad.length ? ': ' + bad.join(',') : ''));
await b.close(); srv.close(); process.exit(falhas ? 1 : 0);
