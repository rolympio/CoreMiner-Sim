// Harness de gravação: navegador real (Playwright), cursor visível, narração como relógio.
import { chromium } from 'file:///D:/Repos/lemo-opuscar/node_modules/playwright-core/index.mjs';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

export const ROOT = path.resolve(import.meta.dirname, '..');
// Idioma da narração (CM_LANG=en|es): grava em originais/NN-<idioma> e lê fonte/roteiros/NN.<idioma>.json. Vazio = português.
export const LANG = process.env.CM_LANG ?? '';
export const SFX = LANG ? '-' + LANG : '';
export const APP = process.env.COREMINER_URL ?? 'http://127.0.0.1:5173/';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const CURSOR = `(() => {
  const mk = () => {
    if (document.getElementById('__cur')) return;
    const c = document.createElement('div'); c.id = '__cur';
    c.style.cssText = 'position:fixed;left:0;top:0;width:28px;height:28px;z-index:2147483647;pointer-events:none;transform:translate(-100px,-100px)';
    c.innerHTML = '<svg width="28" height="28" viewBox="0 0 24 24"><path d="M3 2l7 19 2.6-7.4L20 11z" fill="#fff" stroke="#000" stroke-width="1.4" stroke-linejoin="round"/></svg>';
    const r = document.createElement('div'); r.id = '__rip';
    r.style.cssText = 'position:fixed;left:0;top:0;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;border:3px solid #ffc857;z-index:2147483646;pointer-events:none;opacity:0';
    document.body.append(r, c);
    addEventListener('mousemove', (e) => { c.style.transform = 'translate(' + e.clientX + 'px,' + e.clientY + 'px)'; r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px'; }, true);
    addEventListener('mousedown', () => { r.style.transition = 'none'; r.style.opacity = '1'; r.style.transform = 'scale(.5)'; requestAnimationFrame(() => { r.style.transition = 'all .45s'; r.style.opacity = '0'; r.style.transform = 'scale(1.3)'; }); }, true);
  };
  if (document.body) mk(); else addEventListener('DOMContentLoaded', mk);
})();`;

export function audioDuration(file) {
  return parseFloat(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]).toString());
}

/** Abre um contexto limpo (sem localStorage) gravando 1920×1080. */
export async function session(lesson, { record = true, project = null } = {}) {
  const dir = path.join(ROOT, 'originais', lesson + SFX);
  fs.mkdirSync(path.join(dir, 'capturas'), { recursive: true });
  const browser = await chromium.launch();
  const context = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    acceptDownloads: true, permissions: ['clipboard-read', 'clipboard-write'],
    ...(record ? { recordVideo: { dir: path.join(dir, 'video'), size: { width: 1920, height: 1080 } } } : {}),
  });
  await context.addInitScript(CURSOR);
  const page = await context.newPage();
  const t0 = Date.now();
  const timeline = [];
  const now = () => (Date.now() - t0) / 1000;
  const audioDir = path.join(dir, 'audio');
  const script = JSON.parse(fs.readFileSync(path.join(ROOT, 'fonte', 'roteiros', `${lesson}${LANG ? '.' + LANG : ''}.json`), 'utf8'));
  const text = Object.fromEntries(script.map((s) => [s.id, s]));
  let cx = 960, cy = 540;

  const api = {
    page, context, browser, timeline, now,
    /** Move o cursor de modo visível até (x, y). */
    async move(x, y, ms = 700) {
      const steps = Math.max(8, Math.round(ms / 16));
      await page.mouse.move(x, y, { steps });
      cx = x; cy = y;
    },
    async center(loc) {
      const b = await loc.boundingBox();
      return [b.x + b.width / 2, b.y + b.height / 2];
    },
    async click(loc, opts = {}) {
      await loc.scrollIntoViewIfNeeded();
      const [x, y] = await api.center(loc);
      await api.move(x + (opts.dx ?? 0), y + (opts.dy ?? 0), opts.ms ?? 600);
      await sleep(180);
      await page.mouse.down(); await sleep(70); await page.mouse.up();
      await sleep(opts.after ?? 350);
    },
    async drag(from, to, ms = 1100) {
      await api.move(from[0], from[1], 600);
      await sleep(200);
      await page.mouse.down();
      await page.mouse.move(to[0], to[1], { steps: Math.round(ms / 16) });
      await sleep(250);
      await page.mouse.up();
      cx = to[0]; cy = to[1];
      await sleep(350);
    },
    async type(loc, value, opts = {}) {
      await api.click(loc, opts);
      await page.keyboard.press('Control+a');
      await page.keyboard.type(value, { delay: 90 });
      await sleep(300);
    },
    async shot(name, label) {
      const file = path.join(dir, 'capturas', `${name}.png`);
      await page.screenshot({ path: file }); if (process.env.DEBUG_SHOTS) console.log(name, await page.locator('.react-flow__viewport').getAttribute('style'), JSON.stringify(await page.locator('.react-flow__node').evaluateAll(n => n.map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.x), Math.round(r.y)]; }))), await page.locator('.react-flow__node').count(), (await page.locator('[role=alert]').allInnerTexts()).join('|'));
      timeline.push({ kind: 'shot', name, label, t: now() });
    },
    /** Narra o segmento `id` enquanto `actions` roda; avança só quando os dois terminam. */
    async say(id, actions = async () => {}, { gap = 0.45 } = {}) {
      const file = path.join(audioDir, `${id}.mp3`);
      if (!fs.existsSync(file)) throw new Error(`áudio ausente: ${file}`);
      const dur = audioDuration(file);
      const start = now();
      try { await Promise.all([actions(), sleep(dur * 1000)]); } catch (e) { await page.screenshot({ path: path.join(dir, 'capturas', 'ERRO-' + id + '.png') }); throw e; }
      timeline.push({ kind: 'say', id, t0: start, t1: now(), text: text[id]?.texto ?? '' });
      await sleep(gap * 1000);
    },
    async finish() {
      await sleep(800);
      const video = page.video();
      await context.close();
      const raw = await video?.path();
      await browser.close();
      fs.writeFileSync(path.join(dir, 'timeline.json'), JSON.stringify({ lesson, duration: now(), raw: raw && path.basename(raw), timeline }, null, 2));
      return raw;
    },
  };
  await page.goto(APP);
  await page.waitForSelector('.react-flow__node');
  await sleep(600);
  return api;
}
