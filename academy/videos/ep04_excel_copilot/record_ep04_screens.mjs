/**
 * Gravador de telas reais (Playwright Chromium via Lemo-Opuscar) para o EP04:
 * Excel Add-in HTTPS (planilha desorganizada -> inspeção -> validação -> simulação)
 * + Microsoft 365 Copilot (validação de manifestos, OpenAPI e segurança do proxy).
 */

import { chromium } from 'file:///D:/Repos/lemo-opuscar/node_modules/playwright-core/index.mjs';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const OUT_WORK = path.resolve(process.argv[2]);
const XLSX_PATH = path.resolve(process.argv[3]);
const DUR_INSPECT = Math.max(8, Number(process.argv[4] || '18'));
const DUR_SIM = Math.max(8, Number(process.argv[5] || '20'));
const DUR_COPILOT = Math.max(8, Number(process.argv[6] || '18'));
const REPO_ROOT = path.resolve(import.meta.dirname, '..', '..', '..');

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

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
      const prev = document.getElementById('__cm_banner');
      if (prev) prev.remove();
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
  await locator.scrollIntoViewIfNeeded();
  await sleep(250);
  const box = await locator.boundingBox();
  if (!box) return false;
  const tx = box.x + box.width / 2;
  const ty = box.y + box.height / 2;
  await page.mouse.move(tx, ty, { steps: 20 });
  await sleep(220);
  await page.mouse.down();
  await sleep(90);
  await page.mouse.up();
  return true;
}

async function openTaskpane(browser, recName, badge, label) {
  const recDir = path.join(OUT_WORK, `rec_${recName}`);
  fs.mkdirSync(recDir, { recursive: true });
  const ctx = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    ignoreHTTPSErrors: true,
    recordVideo: { dir: recDir, size: { width: 1920, height: 1080 } },
  });
  await ctx.addInitScript(CURSOR_SCRIPT);
  const page = await ctx.newPage();
  const tStart = Date.now();
  await page.goto('https://localhost:3443/taskpane.html', { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('#btn-test-conn', { state: 'visible', timeout: 15000 });
  await page.evaluate(() => {
    document.body.style.maxWidth = '900px';
    document.body.style.margin = '0 auto';
    document.body.style.paddingBottom = '140px';
  });
  await injectBanner(page, badge, label);
  await page.evaluate(
    () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))),
  );
  await sleep(350);
  const readySec = (Date.now() - tStart) / 1000;
  return { ctx, page, tStart, readySec };
}

async function recordExcelInspect(browser) {
  const { ctx, page, tStart, readySec } = await openTaskpane(
    browser,
    'ep04_inspect',
    '01',
    'Tela Real · Excel Add-in: Conexão e Inspeção Segura',
  );

  // 1. Testar conexão ao vivo
  await page.mouse.move(960, 300, { steps: 10 });
  await sleep(800);
  await smoothClick(page, page.locator('#btn-test-conn'));
  await sleep(2200);

  // 2. Carregar planilha sintética desorganizada (.xlsx) com prompt injection sintético
  const fileInput = page.locator('#local-file-input');
  await fileInput.scrollIntoViewIfNeeded();
  await sleep(500);
  await fileInput.setInputFiles(XLSX_PATH);
  await sleep(1400);

  // 3. Inspecionar dados no CoreMiner -> alerta de segurança + prévia segura
  await smoothClick(page, page.locator('#btn-inspect'));
  await sleep(3200);

  const preview = page.locator('#preview-container');
  if (await preview.isVisible()) {
    await preview.scrollIntoViewIfNeeded();
    await page.mouse.move(960, 560, { steps: 18 });
    await sleep(2600);
  }

  const elapsed = (Date.now() - tStart) / 1000;
  const targetTotal = readySec + DUR_INSPECT + 2.0;
  if (elapsed < targetTotal) {
    await sleep((targetTotal - elapsed) * 1000);
  }
  const vidPath = await page.video().path();
  await ctx.close();
  return { path: vidPath, readySec };
}

async function recordExcelValidateAndSim(browser) {
  const { ctx, page, tStart, readySec } = await openTaskpane(
    browser,
    'ep04_sim',
    '02',
    'Tela Real · Validação Granulométrica + Hidrociclone Plitt',
  );

  // Prepara o estado silenciosamente antes de iniciar o trecho gravado (upload + inspect rápido)
  await page.locator('#local-file-input').setInputFiles(XLSX_PATH);
  await page.locator('#btn-inspect').click();
  await page.waitForSelector('#preview-container:not([hidden])', { timeout: 15000 }).catch(() => {});
  await page.locator('#mapping-form').scrollIntoViewIfNeeded();
  await sleep(350);
  const startInteractiveSec = (Date.now() - tStart) / 1000;

  // 1. Preenche vazões reais e confirma mapeamento humano
  await page.locator('#map-solids-tph').fill('120,0');
  await sleep(700);
  await page.locator('#map-water-tph').fill('48,0');
  await sleep(700);
  await smoothClick(page, page.locator('#map-human-confirm'));
  await sleep(900);

  // 2. Valida e importa granulometria (P80 oficial calculado no backend)
  await smoothClick(page, page.locator('#btn-import-psd'));
  await sleep(2800);

  // 3. Executa Hidrociclone Plitt ao vivo com os dados importados da planilha
  const btnCyc = page.locator('#btn-sim-cyclone');
  await smoothClick(page, btnCyc);
  await sleep(3200);

  const streamsTbl = page.locator('#streams-container');
  if (await streamsTbl.isVisible()) {
    await streamsTbl.scrollIntoViewIfNeeded();
    await page.mouse.move(960, 560, { steps: 18 });
    await sleep(2800);
  }

  const elapsed = (Date.now() - tStart) / 1000;
  const targetTotal = startInteractiveSec + DUR_SIM + 2.0;
  if (elapsed < targetTotal) {
    await sleep((targetTotal - elapsed) * 1000);
  }
  const vidPath = await page.video().path();
  await ctx.close();
  return { path: vidPath, readySec: Math.max(readySec, startInteractiveSec) };
}

function runCmd(bin, args, cwd = REPO_ROOT) {
  const res = spawnSync(bin, args, { cwd, encoding: 'utf8', timeout: 25000 });
  const text = ((res.stdout || '') + (res.stderr ? `\n${res.stderr}` : ''))
    .replace(/\x1b\[[0-9;]*m/g, '')
    .trim();
  return { status: res.status ?? 0, text };
}

async function recordCopilotValidation(browser) {
  const excelDir = path.join(REPO_ROOT, 'integrations', 'excel');
  const manifestCheck = runCmd('node', ['scripts/validate-manifest.mjs'], excelDir);
  const m365Check = runCmd('node', ['integrations/microsoft/scripts/package-m365-app.mjs'], REPO_ROOT);
  const securityTests = runCmd(
    'node',
    [
      '--test',
      '../../tests/integrations/microsoft/m365-manifests.test.ts',
      '../../tests/integrations/microsoft/proxy-security.test.ts',
    ],
    excelDir,
  );
  const openapiProbe = runCmd(
    'uv',
    [
      '--directory',
      REPO_ROOT,
      'run',
      '--no-sync',
      'python',
      '-c',
      [
        'import json, urllib.request',
        'spec = json.loads(urllib.request.urlopen("http://127.0.0.1:8000/openapi.json", timeout=5).read())',
        'print("OpenAPI:", spec["info"]["title"], "v" + spec["info"]["version"])',
        'for p, methods in list(spec["paths"].items())[:8]:',
        '    print("  •", ",".join(m.upper() for m in methods), p)',
      ].join('\n'),
    ],
    REPO_ROOT,
  );

  const panels = [
    {
      tag: 'Manifesto Excel Add-in (Office.js XML)',
      cmd: '$ node integrations/excel/scripts/validate-manifest.mjs',
      out: manifestCheck.text.split(/\r?\n/).slice(0, 10).join('\n'),
      ok: manifestCheck.status === 0,
    },
    {
      tag: 'Pacote Microsoft 365 Copilot (Declarative Agent + Plugin)',
      cmd: '$ node integrations/microsoft/scripts/package-m365-app.mjs',
      out: m365Check.text.split(/\r?\n/).slice(0, 10).join('\n'),
      ok: m365Check.status === 0,
    },
    {
      tag: 'Contrato OpenAPI Ao Vivo (127.0.0.1:8000)',
      cmd: '$ GET http://127.0.0.1:8000/openapi.json',
      out: openapiProbe.text.split(/\r?\n/).slice(0, 10).join('\n'),
      ok: openapiProbe.status === 0,
    },
    {
      tag: 'Suíte Real: Manifestos M365 + Segurança do Proxy HTTPS',
      cmd: '$ node --test m365-manifests.test.ts proxy-security.test.ts',
      out: securityTests.text
        .split(/\r?\n/)
        .filter((l) => /ℹ|✔|pass|fail|tests|suites/i.test(l))
        .slice(-10)
        .join('\n'),
      ok: securityTests.status === 0,
    },
  ];

  const html = `<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><style>
  * { box-sizing:border-box; margin:0; padding:0; }
  body { background:#1e2022; color:#e6e8ea; font-family:"Segoe UI",system-ui,sans-serif; width:1920px; height:1080px; overflow:hidden; padding:32px 64px 118px; display:flex; flex-direction:column; gap:18px; }
  .top { display:flex; align-items:center; justify-content:space-between; border-bottom:1.5px solid #55595e; padding-bottom:12px; }
  .badge { background:#f0c05e; color:#181a1c; font-weight:800; padding:4px 12px; border-radius:8px; margin-right:12px; font-size:22px; }
  .title { font-size:28px; font-weight:700; display:flex; align-items:center; }
  .sub { color:#a4abb3; font-size:18px; }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:20px; flex:1; min-height:0; }
  .card { background:#121417; border:1.8px solid #4c9be0; border-radius:14px; overflow:hidden; display:flex; flex-direction:column; opacity:0; transform:translateY(18px); transition:all 0.55s ease-out; }
  .card.show { opacity:1; transform:translateY(0); }
  .bar { background:#282b2e; padding:10px 16px; font:700 16px "Segoe UI",sans-serif; color:#4c9be0; display:flex; justify-content:space-between; border-bottom:1px solid #3c4045; }
  .ok { color:#5bd39b; font-weight:800; }
  .body { padding:16px 18px; font:500 16px/1.45 Consolas,monospace; white-space:pre-wrap; overflow:hidden; color:#e6e8ea; }
  .cmd { color:#f0c05e; font-weight:700; margin-bottom:10px; }
</style></head><body>
  <div class="top">
    <div class="title"><span class="badge">03</span>Microsoft 365 Copilot · Manifestos, OpenAPI e Proxy Seguro</div>
    <div class="sub">Validações reais executadas ao vivo nesta estação</div>
  </div>
  <div class="grid">
    ${panels
      .map(
        (p, i) => `
      <div class="card" id="c${i}">
        <div class="bar"><span>${esc(p.tag)}</span><span class="ok">${p.ok ? 'PASS' : 'CHECK'}</span></div>
        <div class="body"><div class="cmd">${esc(p.cmd)}</div><div>${esc(p.out)}</div></div>
      </div>`,
      )
      .join('')}
  </div>
</body></html>`;

  const recDir = path.join(OUT_WORK, 'rec_ep04_copilot');
  fs.mkdirSync(recDir, { recursive: true });
  const htmlPath = path.join(OUT_WORK, 'ep04_copilot.html');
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
  for (let i = 0; i < panels.length; i += 1) {
    await page.evaluate((idx) => document.getElementById(`c${idx}`)?.classList.add('show'), i);
    await sleep(2200);
  }
  const elapsed = (Date.now() - tStart) / 1000;
  const targetTotal = readySec + DUR_COPILOT + 2.0;
  if (elapsed < targetTotal) {
    await sleep((targetTotal - elapsed) * 1000);
  }
  const vidPath = await page.video().path();
  await ctx.close();
  return { path: vidPath, readySec };
}

const browser = await chromium.launch();
try {
  const inspectRec = await recordExcelInspect(browser);
  const simRec = await recordExcelValidateAndSim(browser);
  const copilotRec = await recordCopilotValidation(browser);
  console.log(
    JSON.stringify({
      inspectVid: inspectRec.path,
      inspectReadySec: Number(inspectRec.readySec.toFixed(3)),
      simVid: simRec.path,
      simReadySec: Number(simRec.readySec.toFixed(3)),
      copilotVid: copilotRec.path,
      copilotReadySec: Number(copilotRec.readySec.toFixed(3)),
    }),
  );
} finally {
  await browser.close();
}
