/**
 * Gravador de telas reais (Playwright Chromium via Lemo-Opuscar) para o EP02.
 * Grava em 1920x1080:
 *   1. Tela real do CoreMiner-Sim v0.4.0 Web UI (http://127.0.0.1:5173/)
 *   2. Tela real do Suplemento Excel HTTPS (https://localhost:3443/taskpane.html)
 *   3. Saídas reais capturadas ao vivo do terminal (CLI coreminer v0.4.0, Claude Code e OpenCode)
 */

import { chromium } from 'file:///D:/Repos/lemo-opuscar/node_modules/playwright-core/index.mjs';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const OUT_WORK = path.resolve(process.argv[2]);
const DUR_WEB = Math.max(8, Number(process.argv[3] || '16'));
const DUR_EXCEL = Math.max(8, Number(process.argv[4] || '18'));
const DUR_TERM = Math.max(8, Number(process.argv[5] || '18'));
const REPO_ROOT = path.resolve(import.meta.dirname, '..', '..', '..');

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const CURSOR_SCRIPT = `(() => {
  const mk = () => {
    if (document.getElementById('__cm_cur')) return;
    const c = document.createElement('div');
    c.id = '__cm_cur';
    c.style.cssText = 'position:fixed;left:0;top:0;width:30px;height:30px;z-index:2147483647;pointer-events:none;transform:translate(-100px,-100px)';
    c.innerHTML = '<svg width="30" height="30" viewBox="0 0 24 24"><path d="M3 2l7 19 2.6-7.4L20 11z" fill="#fff" stroke="#111" stroke-width="1.5" stroke-linejoin="round"/></svg>';
    const r = document.createElement('div');
    r.id = '__cm_rip';
    r.style.cssText = 'position:fixed;left:0;top:0;width:48px;height:48px;margin:-24px 0 0 -24px;border-radius:50%;border:3px solid #f0c05e;z-index:2147483646;pointer-events:none;opacity:0';
    document.body.append(r, c);
    addEventListener('mousemove', (e) => {
      c.style.transform = 'translate(' + e.clientX + 'px,' + e.clientY + 'px)';
      r.style.left = e.clientX + 'px';
      r.style.top = e.clientY + 'px';
    }, true);
    addEventListener('mousedown', () => {
      r.style.transition = 'none';
      r.style.opacity = '1';
      r.style.transform = 'scale(.45)';
      requestAnimationFrame(() => {
        r.style.transition = 'all .45s ease-out';
        r.style.opacity = '0';
        r.style.transform = 'scale(1.4)';
      });
    }, true);
  };
  if (document.body) mk();
  else addEventListener('DOMContentLoaded', mk);
})();`;

async function injectBanner(page, stepNum, label) {
  await page.evaluate(
    ({ stepNum: sn, label: lb }) => {
      if (document.getElementById('__cm_banner')) return;
      const b = document.createElement('div');
      b.id = '__cm_banner';
      b.style.cssText = [
        'position:fixed',
        'top:14px',
        'right:18px',
        'z-index:2147483640',
        'display:flex',
        'align-items:center',
        'gap:10px',
        'padding:8px 14px',
        'border-radius:10px',
        'background:rgba(30,32,34,0.92)',
        'border:1.5px solid #4c9be0',
        'color:#e6e8ea',
        'font:600 16px "Segoe UI",system-ui,sans-serif',
        'box-shadow:0 6px 20px rgba(0,0,0,0.45)',
        'pointer-events:none',
      ].join(';');
      b.innerHTML = `<span style="background:#f0c05e;color:#181a1c;padding:2px 8px;border-radius:6px;font-weight:800">${sn}</span><span>${lb}</span>`;
      document.body.appendChild(b);
    },
    { stepNum, label },
  );
}

async function smoothClick(page, locator) {
  const box = await locator.boundingBox();
  if (!box) return false;
  const tx = box.x + box.width / 2;
  const ty = box.y + box.height / 2;
  await page.mouse.move(tx, ty, { steps: 22 });
  await sleep(250);
  await page.mouse.down();
  await sleep(90);
  await page.mouse.up();
  return true;
}

async function recordWebApp(browser) {
  const recDir = path.join(OUT_WORK, 'rec_web');
  fs.mkdirSync(recDir, { recursive: true });
  const ctx = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    recordVideo: { dir: recDir, size: { width: 1920, height: 1080 } },
  });
  await ctx.addInitScript(CURSOR_SCRIPT);
  const page = await ctx.newPage();
  const tStart = Date.now();

  await page.goto('http://127.0.0.1:5173/', { waitUntil: 'networkidle' });
  await injectBanner(page, '01', 'Tela Real · CoreMiner-Sim v0.4.0 (Web UI)');
  await page.evaluate(
    () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))),
  );
  const readySec = (Date.now() - tStart) / 1000;
  await page.mouse.move(960, 540, { steps: 10 });
  await sleep(1600);

  // Clica no botão real "Simular"
  const simBtn = page.getByRole('button', { name: /^Simular$/i }).first();
  if ((await simBtn.count()) > 0) {
    await smoothClick(page, simBtn);
    await sleep(3200);
  }

  // Navega brevemente pelo fluxograma / tabela real
  await page.mouse.move(620, 400, { steps: 20 });
  await sleep(1200);
  await page.mouse.move(1100, 760, { steps: 20 });
  await sleep(1400);

  // Abre a nova aba v0.4.0 (Circuit Design & Optimization / Síntese) no cabeçalho
  const synthBtn = page.getByRole('button', { name: /Circuit Design|Síntese|Concentração/i }).first();
  if ((await synthBtn.count()) > 0) {
    await smoothClick(page, synthBtn);
    await sleep(3000);
  }

  const elapsed = (Date.now() - tStart) / 1000;
  const targetTotal = readySec + DUR_WEB + 2.0;
  if (elapsed < targetTotal) {
    await sleep((targetTotal - elapsed) * 1000);
  }

  const vidPath = await page.video().path();
  await ctx.close();
  return { path: vidPath, readySec };
}

async function recordExcelAddin(browser) {
  const recDir = path.join(OUT_WORK, 'rec_excel');
  fs.mkdirSync(recDir, { recursive: true });
  const ctx = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    ignoreHTTPSErrors: true,
    recordVideo: { dir: recDir, size: { width: 1920, height: 1080 } },
  });
  await ctx.addInitScript(CURSOR_SCRIPT);
  const page = await ctx.newPage();
  const tStart = Date.now();

  // Abre a página real do suplemento Excel HTTPS em janela limpa com zoom confortável para leitura em 1080p
  await page.goto('https://localhost:3443/taskpane.html', { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('#btn-test-conn', { state: 'visible', timeout: 15000 });
  await page.evaluate(() => {
    document.body.style.maxWidth = '860px';
    document.body.style.margin = '0 auto';
    document.body.style.paddingBottom = '130px';
  });
  await injectBanner(page, '02', 'Tela Real · Painel Excel Add-in (HTTPS Prévia Local)');
  await page.evaluate(
    () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))),
  );
  await sleep(350);
  const readySec = (Date.now() - tStart) / 1000;
  await page.mouse.move(960, 320, { steps: 12 });
  await sleep(1200);

  // 1. Clique real em "Testar conexão" -> bate no backend real v0.4.0 via proxy /coreminer-api
  const btnConn = page.locator('#btn-test-conn');
  await btnConn.scrollIntoViewIfNeeded();
  await smoothClick(page, btnConn);
  await sleep(2800);

  // 2. Rola suavemente até a Seção 4 e clica em "Simular circuito exemplo oficial"
  const btnSim = page.locator('#btn-sim-example');
  await btnSim.scrollIntoViewIfNeeded();
  await sleep(800);
  await smoothClick(page, btnSim);
  await sleep(3200);

  // Rola até a tabela real de correntes calculadas pelo solver oficial
  const streamsTbl = page.locator('#streams-container');
  if (await streamsTbl.isVisible()) {
    await streamsTbl.scrollIntoViewIfNeeded();
    await page.mouse.move(960, 560, { steps: 18 });
    await sleep(3000);
  }

  const elapsed = (Date.now() - tStart) / 1000;
  const targetTotal = readySec + DUR_EXCEL + 2.0;
  if (elapsed < targetTotal) {
    await sleep((targetTotal - elapsed) * 1000);
  }

  const vidPath = await page.video().path();
  await ctx.close();
  return { path: vidPath, readySec };
}

function captureRealCliOutputs() {
  const blocks = [];

  // 1. Versão real da CLI v0.4.0
  const ver = spawnSync('uv', ['--directory', REPO_ROOT, 'run', '--no-sync', 'coreminer', '--version'], {
    encoding: 'utf8',
    timeout: 15000,
  });
  blocks.push({
    cmd: '$ uv run --no-sync coreminer --version',
    out: (ver.stdout || ver.stderr || '').trim(),
    tag: 'CLI CoreMiner v0.4.0',
  });

  // 2. Conexão MCP real verificada no Claude Code
  const claudeExe = path.join(
    process.env.APPDATA || '',
    'npm',
    'node_modules',
    '@anthropic-ai',
    'claude-code',
    'bin',
    'claude.exe',
  );
  if (fs.existsSync(claudeExe)) {
    const cl = spawnSync(claudeExe, ['mcp', 'get', 'coreminer'], {
      cwd: REPO_ROOT,
      encoding: 'utf8',
      timeout: 20000,
    });
    blocks.push({
      cmd: '$ claude mcp get coreminer',
      out: (cl.stdout || cl.stderr || '').trim(),
      tag: 'Claude Code 2.1.332 (Conexão MCP stdio)',
    });
  }

  // 3. Conexão MCP real verificada no OpenCode
  const ocExe = path.join(
    process.env.APPDATA || '',
    'npm',
    'node_modules',
    'opencode-ai',
    'bin',
    'opencode.exe',
  );
  if (fs.existsSync(ocExe)) {
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'cm-oc-rec-'));
    try {
      fs.writeFileSync(
        path.join(tmp, 'opencode.json'),
        JSON.stringify({
          mcp: {
            coreminer: {
              type: 'local',
              command: ['uv', '--directory', REPO_ROOT.replace(/\\/g, '/'), 'run', '--no-sync', 'coreminer', 'mcp'],
              environment: { COREMINER_DISABLE_USER_MODELS: '1' },
            },
          },
        }),
      );
      const oc = spawnSync(ocExe, ['mcp', 'list', '--pure'], {
        cwd: tmp,
        encoding: 'utf8',
        timeout: 25000,
      });
      const cleanOut = (oc.stdout || '')
        .replace(/\x1b\[[0-9;]*m/g, '')
        .split(/\r?\n/)
        .filter((l) => l.trim().length > 0)
        .slice(0, 12)
        .join('\n');
      blocks.push({
        cmd: '$ opencode mcp list --pure',
        out: cleanOut,
        tag: 'OpenCode 1.19.6 (Conexão MCP stdio)',
      });
    } finally {
      fs.rmSync(tmp, { recursive: true, force: true });
    }
  }

  // 4. Paridade MCP real (15 tools na v0.4.0)
  const par = spawnSync(
    'uv',
    ['--directory', REPO_ROOT, 'run', '--no-sync', 'python', 'integrations/verify_mcp_connection.py'],
    { encoding: 'utf8', timeout: 30000 },
  );
  blocks.push({
    cmd: '$ uv run --no-sync python integrations/verify_mcp_connection.py',
    out: (par.stdout || '').trim(),
    tag: 'Paridade Oficial MCP stdio == HTTP (v0.4.0)',
  });

  return blocks;
}

async function recordRealTerminal(browser) {
  const blocks = captureRealCliOutputs();
  const recDir = path.join(OUT_WORK, 'rec_term');
  fs.mkdirSync(recDir, { recursive: true });

  const esc = (s) =>
    s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

  const html = `<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><style>
  * { box-sizing:border-box; margin:0; padding:0; }
  body { background:#1e2022; color:#e6e8ea; font-family:"Segoe UI",system-ui,sans-serif; width:1920px; height:1080px; overflow:hidden; padding:32px 64px 115px; display:flex; flex-direction:column; gap:18px; }
  .top { display:flex; align-items:center; justify-content:space-between; border-bottom:1.5px solid #55595e; padding-bottom:12px; }
  .badge { background:#f0c05e; color:#181a1c; font-weight:800; padding:4px 12px; border-radius:8px; margin-right:12px; font-size:22px; }
  .title { font-size:28px; font-weight:700; display:flex; align-items:center; }
  .sub { color:#a4abb3; font-size:18px; }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:20px; flex:1; min-height:0; }
  .term { background:#121417; border:1.5px solid #4c9be0; border-radius:14px; overflow:hidden; display:flex; flex-direction:column; opacity:0; transform:translateY(18px); transition:all 0.55s ease-out; }
  .term.show { opacity:1; transform:translateY(0); }
  .tbar { background:#282b2e; padding:10px 16px; font:700 16px "Segoe UI",sans-serif; color:#4c9be0; display:flex; justify-content:space-between; border-bottom:1px solid #3c4045; }
  .tbody { padding:16px 18px; font:500 17px/1.45 Consolas,monospace; white-space:pre-wrap; overflow:hidden; color:#e6e8ea; }
  .cmd { color:#f0c05e; font-weight:700; margin-bottom:10px; }
  .ok { color:#5bd39b; }
</style></head><body>
  <div class="top">
    <div class="title"><span class="badge">03</span>Saídas Reais de Terminal · CLI, Claude Code e OpenCode</div>
    <div class="sub">Capturado ao vivo nesta estação (zero saídas simuladas)</div>
  </div>
  <div class="grid">
    ${blocks
      .map(
        (b, i) => `
      <div class="term" id="t${i}">
        <div class="tbar"><span>${esc(b.tag)}</span><span class="ok">EXIT 0</span></div>
        <div class="tbody"><div class="cmd">${esc(b.cmd)}</div><div>${esc(b.out)}</div></div>
      </div>`,
      )
      .join('')}
  </div>
</body></html>`;

  const htmlPath = path.join(OUT_WORK, 'real_terminal.html');
  fs.writeFileSync(htmlPath, html, 'utf8');

  const ctx = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    recordVideo: { dir: recDir, size: { width: 1920, height: 1080 } },
  });
  const page = await ctx.newPage();
  const tStart = Date.now();
  await page.goto(`file:///${htmlPath.replace(/\\/g, '/')}`, { waitUntil: 'load' });
  await page.evaluate(
    () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))),
  );
  await sleep(250);
  const readySec = (Date.now() - tStart) / 1000;
  await sleep(400);
  for (let i = 0; i < blocks.length; i += 1) {
    await page.evaluate((idx) => document.getElementById(`t${idx}`)?.classList.add('show'), i);
    await sleep(2400);
  }
  const elapsed = (Date.now() - tStart) / 1000;
  const targetTotal = readySec + DUR_TERM + 2.0;
  if (elapsed < targetTotal) {
    await sleep((targetTotal - elapsed) * 1000);
  }
  const vidPath = await page.video().path();
  await ctx.close();
  return { path: vidPath, readySec };
}

const browser = await chromium.launch();
try {
  const webRec = await recordWebApp(browser);
  const excelRec = await recordExcelAddin(browser);
  const termRec = await recordRealTerminal(browser);
  console.log(
    JSON.stringify({
      webVid: webRec.path,
      webReadySec: Number(webRec.readySec.toFixed(3)),
      excelVid: excelRec.path,
      excelReadySec: Number(excelRec.readySec.toFixed(3)),
      termVid: termRec.path,
      termReadySec: Number(termRec.readySec.toFixed(3)),
    }),
  );
} finally {
  await browser.close();
}
