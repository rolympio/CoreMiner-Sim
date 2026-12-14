// Busca local, filtros, player com capítulos e galeria. Sem dependências e sem chamadas de rede além de assets locais.
const root = document.documentElement.dataset.root || '';
const norm = (s) => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();

// --- busca (tolerante a acentos e caixa) ---
const q = document.getElementById('q'), box = document.getElementById('resultados');
let index = null;
async function load() { if (!index) index = (await (await fetch(root + 'assets/busca.json')).json()).map((e) => ({ ...e, n: norm(e.title + ' ' + e.tags.join(' ') + ' ' + e.text), nt: norm(e.title) })); }
function snippet(e, terms) { const t = e.text.replace(/\s+/g, ' '); const n = norm(t); const k = n.indexOf(terms[0]); const s = Math.max(0, k - 40); return k < 0 ? t.slice(0, 90) : '…' + t.slice(s, s + 110) + '…'; }
q?.addEventListener('input', async () => {
  const terms = norm(q.value).split(/\s+/).filter((x) => x.length > 1);
  if (!terms.length) { box.hidden = true; return; }
  await load();
  const hits = index.filter((e) => terms.every((t) => e.n.includes(t))).map((e) => ({ e, s: terms.reduce((a, t) => a + (e.nt.includes(t) ? 5 : 0) + 1, 0) })).sort((a, b) => b.s - a.s).slice(0, 12);
  box.innerHTML = hits.length ? hits.map(({ e }) => `<li><a href="${root}${e.url}">${e.title}<small></small></a></li>`).join('') : '<li><span style="padding:.5rem .6rem;display:block">Nada encontrado.</span></li>';
  hits.forEach(({ e }, i) => { box.querySelectorAll('small')[i].textContent = snippet(e, terms); });
  box.hidden = false;
});
document.addEventListener('keydown', (ev) => { if (ev.key === 'Escape' && box && !box.hidden) { box.hidden = true; q.focus(); } });
document.addEventListener('click', (ev) => { if (box && !ev.target.closest('.busca')) box.hidden = true; });

// --- filtros por assunto ---
document.querySelectorAll('.filtro').forEach((b) => b.addEventListener('click', () => {
  document.querySelectorAll('.filtro').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
  const tag = b.dataset.tag;
  document.querySelectorAll('#cards .card').forEach((c) => { c.hidden = !!tag && !c.dataset.tags.split(' ').includes(tag); });
}));

// --- player: capítulos, transcrição e links no instante do vídeo ---
const video = document.querySelector('.video video');
if (video) {
  const chapters = JSON.parse(video.dataset.chapters || '[]');
  const seek = (t) => { video.preload = 'auto'; video.currentTime = t; video.scrollIntoView({ block: 'center' }); video.focus({ preventScroll: true }); video.play().catch(() => {}); };
  document.querySelectorAll('button.cap').forEach((b) => b.addEventListener('click', () => seek(+b.dataset.t)));
  document.querySelectorAll('a.seek').forEach((a) => a.addEventListener('click', (ev) => { ev.preventDefault(); const c = chapters.find((x) => x.id === a.dataset.chapter); if (c) seek(c.t0); }));
  const t = new URLSearchParams(location.search).get('t'); if (t) video.addEventListener('loadedmetadata', () => { video.currentTime = +t; }, { once: true });
}

// --- galeria ampliável ---
const dlg = document.getElementById('lightbox');
document.querySelectorAll('a.zoom').forEach((a) => a.addEventListener('click', (ev) => { ev.preventDefault(); dlg.querySelector('img').src = a.href; dlg.querySelector('img').alt = a.querySelector('img').alt; dlg.querySelector('p').textContent = a.dataset.caption; dlg.showModal(); }));
dlg?.addEventListener('click', (ev) => { if (ev.target === dlg) dlg.close(); });
