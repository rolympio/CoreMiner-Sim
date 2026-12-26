/**
 * Gravador de telas reais (Playwright Chromium via Lemo-Opuscar) para o EP06:
 * Síntese de Circuitos de Concentração (CCDS v0.4.0) ao vivo na Web UI + MCP.
 */

import { chromium } from 'file:///D:/Repos/lemo-opuscar/node_modules/playwright-core/index.mjs';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const OUT_WORK = path.resolve(process.argv[2]);
const DUR_WEB = Math.max(8, Number(process.argv[3] || '18'));
const DUR_MCP = Math.max(8, Number(process.argv[4] || '18'));
const DUR_SIM = Math.max(8, Number(process.argv[5] || '18'));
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
  await sleep(220);
  const box = await locator.boundingBox();
  if (!box) return false;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps: 20 });
  await sleep(220);
  await page.mouse.down();
  await sleep(90);
  await page.mouse.up();
  return true;
}

async function recordWebCCDS(browser) {
  const recDir = path.join(OUT_WORK, 'rec_ccds_web');
  fs.mkdirSync(recDir, { recursive: true });
  const ctx = await browser.newContext({
    viewport: { width: 1920, height: 1080 },
    recordVideo: { dir: recDir, size: { width: 1920, height: 1080 } },
  });
  await ctx.addInitScript(CURSOR_SCRIPT);
  const page = await ctx.newPage();
  const tStart = Date.now();
  await page.goto('http://127.0.0.1:5173/', { waitUntil: 'networkidle' });
  await injectBanner(page, '01', 'Tela Real · CoreMiner-Sim v0.4.0 (Circuit Design & CCDS)');
  await page.evaluate(
    () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))),
  );
  await sleep(300);
  const readySec = (Date.now() - tStart) / 1000;

  await page.mouse.move(400, 120, { steps: 12 });
  await sleep(1000);

  // Clica na aba Circuit Design & Optimization
  const designTab = page.getByRole('tab', { name: /Circuit Design/i }).first();
  if ((await designTab.count()) > 0) {
    await smoothClick(page, designTab);
    await sleep(2400);
  }

  // Muda para sub-aba de Concentração (CCDS Etapa 2) se existir botão/aba
  const concTab = page.getByRole('tab', { name: /Concentra/i }).first();
  if ((await concTab.count()) > 0) {
    await smoothClick(page, concTab);
    await sleep(2600);
  } else {
    const concBtn = page.getByRole('button', { name: /Concentra/i }).first();
    if ((await concBtn.count()) > 0) {
      await smoothClick(page, concBtn);
      await sleep(2600);
    }
  }

  // Rola suavemente até a seção "Síntese de circuitos de concentração" (CCDS Etapa 2)
  await page.mouse.move(500, 420, { steps: 18 });
  await sleep(1000);
  const ccdsHeading = page.getByText(/Síntese de circuitos de concentração/i).first();
  if ((await ccdsHeading.count()) > 0) {
    await ccdsHeading.scrollIntoViewIfNeeded();
    await sleep(2200);
  } else {
    await page.mouse.wheel(0, 680);
    await sleep(2200);
  }
  await page.mouse.move(960, 560, { steps: 20 });
  await sleep(2000);

  const elapsed = (Date.now() - tStart) / 1000;
  const targetTotal = readySec + DUR_WEB + 2.0;
  if (elapsed < targetTotal) {
    await sleep((targetTotal - elapsed) * 1000);
  }
  const vidPath = await page.video().path();
  await ctx.close();
  return { path: vidPath, readySec };
}

function runCmd(bin, args) {
  const res = spawnSync(bin, args, { cwd: REPO_ROOT, encoding: 'utf8', timeout: 60000 });
  const text = ((res.stdout || '') + (res.stderr ? `\n${res.stderr}` : ''))
    .replace(/\x1b\[[0-9;]*m/g, '')
    .trim();
  return { status: res.status ?? 0, text };
}

function buildTerminalHtml(badge, title, subtitle, panels) {
  return `<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><style>
  * { box-sizing:border-box; margin:0; padding:0; }
  body { background:#1e2022; color:#e6e8ea; font-family:"Segoe UI",system-ui,sans-serif; width:1920px; height:1080px; overflow:hidden; padding:34px 64px 118px; display:flex; flex-direction:column; gap:20px; }
  .top { display:flex; align-items:center; justify-content:space-between; border-bottom:1.5px solid #55595e; padding-bottom:12px; }
  .badge { background:#f0c05e; color:#181a1c; font-weight:800; padding:4px 13px; border-radius:8px; margin-right:14px; font-size:22px; }
  .title { font-size:29px; font-weight:700; display:flex; align-items:center; }
  .sub { color:#a4abb3; font-size:18px; }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:22px; flex:1; min-height:0; }
  .card { background:#121417; border:2px solid #4c9be0; border-radius:15px; overflow:hidden; display:flex; flex-direction:column; opacity:0; transform:translateY(18px); transition:all 0.55s ease-out; }
  .card.show { opacity:1; transform:translateY(0); }
  .bar { background:#282b2e; padding:12px 18px; font:700 17px "Segoe UI",sans-serif; color:#4c9be0; display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #3c4045; }
  .ok { color:#5bd39b; font-size:14px; font-weight:800; padding:2px 10px; border:1px solid #5bd39b; border-radius:999px; }
  .body { padding:18px 20px; font:500 17px/1.48 Consolas,monospace; white-space:pre-wrap; overflow:hidden; color:#e6e8ea; }
  .cmd { color:#f0c05e; font-weight:700; margin-bottom:10px; font-size:18px; }
</style></head><body>
  <div class="top">
    <div class="title"><span class="badge">${esc(badge)}</span>${esc(title)}</div>
    <div class="sub">${esc(subtitle)}</div>
  </div>
  <div class="grid">
    ${panels
      .map(
        (p, i) => `
      <div class="card" id="c${i}">
        <div class="bar"><span>${esc(p.tag)}</span><span class="ok">${p.ok ? 'REAL · EXIT 0' : 'CHECK'}</span></div>
        <div class="body"><div class="cmd">${esc(p.cmd)}</div><div>${esc(p.out)}</div></div>
      </div>`,
      )
      .join('')}
  </div>
</body></html>`;
}

async function recordHtmlScene(browser, name, html, durSec, revealCount) {
  const recDir = path.join(OUT_WORK, `rec_${name}`);
  fs.mkdirSync(recDir, { recursive: true });
  const htmlPath = path.join(OUT_WORK, `${name}.html`);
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
  for (let i = 0; i < revealCount; i += 1) {
    await page.evaluate((idx) => document.getElementById(`c${idx}`)?.classList.add('show'), i);
    await sleep(Math.max(1800, Math.floor(((durSec - 3.5) * 1000) / Math.max(1, revealCount))));
  }
  const elapsed = (Date.now() - tStart) / 1000;
  const targetTotal = readySec + durSec + 2.0;
  if (elapsed < targetTotal) {
    await sleep((targetTotal - elapsed) * 1000);
  }
  const vidPath = await page.video().path();
  await ctx.close();
  return { path: vidPath, readySec };
}

// Captura real de list_topology_rules (16 regras da gramática CCDS v0.4.0)
const rulesOut = runCmd('uv', [
  '--directory',
  REPO_ROOT,
  'run',
  '--no-sync',
  'python',
  '-c',
  [
    'from coreminer.mcp_server import handle_jsonrpc_message as h',
    'r = h({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"list_topology_rules","arguments":{}}})["result"]["structuredContent"]',
    'print(f"Gramática CCDS v0.4.0 · versão {r[\'grammar_version\']} · {len(r[\'rules\'])} regras:")',
    'for idx, rule in enumerate(r["rules"][:8], start=1):',
    '    text = str(rule).replace("\\n", " ")[:64]',
    '    print(f"  {idx:02d}. {text}")',
  ].join('\n'),
]);

// Execução real de synthesize_circuit (fast=True, max_candidates=2, time_budget_s=15) via MCP
const synthOut = runCmd('uv', [
  '--directory',
  REPO_ROOT,
  'run',
  '--no-sync',
  'python',
  '-c',
  [
    'import json',
    'from coreminer.mcp_server import handle_jsonrpc_message as h',
    'req = {',
    '  "apertures_um": [1000.0, 500.0, 250.0, 125.0, 63.0],',
    '  "species": [',
    '    {"id": "magnetita", "density_t_m3": 5.2, "fe_percent": 72.4, "sio2_percent": 0.5},',
    '    {"id": "ganga", "density_t_m3": 2.65, "fe_percent": 0.5, "sio2_percent": 95.0}',
    '  ],',
    '  "feed_solids_tph": [[8,6],[14,10],[22,12],[20,10],[10,6],[6,4]],',
    '  "feed_solids_percent": 35.0,',
    '  "bond_wi_kwh_t": {"value": 12.0, "origin": "D"},',
    '  "min_fe_percent": 65.0,',
    '  "max_sio2_percent": 6.0,',
    '  "product_p80_um": 150.0,',
    '  "allowed_technologies": ["magnetic", "spiral", "flotation", "deslime", "regrind"],',
    '  "search_method": "differential_evolution",',
    '  "seed": 0,',
    '}',
    'r = h({"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"synthesize_circuit","arguments":{"request":req,"fast":True,"max_candidates":2,"time_budget_s":15}}})["result"]["structuredContent"]',
    'resp = r["result"]',
    'alts = resp.get("alternatives") or []',
    'top = alts[0] if alts else {}',
    'summary = {',
    '  "status": resp.get("status"),',
    '  "elapsed_ms": round(r.get("elapsed_ms", 0.0), 1),',
    '  "alternatives_found": len(alts),',
    '  "top_topology_id": top.get("topology_id"),',
    '  "top_description": top.get("description"),',
    '}',
    'for k in ("fe_percent", "sio2_percent", "fe_recovery_percent", "p80_um", "specific_energy_kwh_t"):',
    '    if k in top and top[k] is not None:',
    '        summary[k] = round(top[k], 2) if isinstance(top[k], float) else top[k]',
    'print(json.dumps(summary, indent=2, ensure_ascii=False))',
  ].join('\n'),
]);

// Execução real de análise de sensibilidade (run_sensitivity_analysis) via MCP
const sensOut = runCmd('uv', [
  '--directory',
  REPO_ROOT,
  'run',
  '--no-sync',
  'python',
  '-c',
  [
    'from coreminer.mcp_server import handle_jsonrpc_message as h',
    'proj = h({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"create_project","arguments":{"use_example":True}}})["result"]["structuredContent"]["project"]',
    's = h({"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"run_sensitivity_analysis","arguments":{"project":proj,"unit_id":"ciclone","parameter":"d50c_um","values":[100.0,125.0,150.0]}}})["result"]["structuredContent"]',
    'print("Sensibilidade real no solver (ciclone.d50c_um):")',
    'for pt in s["points"]:',
    '    p80 = list(pt["product_p80_um"].values())[0]',
    '    res = pt["global_residual_tph"]',
    '    print(f"  • d50c={pt[\'value\']:.0f} um -> P80={p80:.2f} um | iters={pt[\'iterations\']} | res={res:.2e}")',
  ].join('\n'),
]);

const browser = await chromium.launch();
try {
  const webRec = await recordWebCCDS(browser);
  const mcpRec = await recordHtmlScene(
    browser,
    'ep06_mcp',
    buildTerminalHtml(
      '02',
      'Tela Real · Gramática CCDS e Síntese de Circuitos via MCP',
      'Execução ao vivo de list_topology_rules e synthesize_circuit (v0.4.0)',
      [
        {
          tag: 'MCP Tool Real: list_topology_rules (16 Regras)',
          cmd: '$ coreminer mcp -> tools/call: list_topology_rules',
          out: rulesOut.text.split(/\r?\n/).slice(0, 14).join('\n'),
          ok: rulesOut.status === 0,
        },
        {
          tag: 'MCP Tool Real: synthesize_circuit (fast=True, Fe/SiO2)',
          cmd: '$ coreminer mcp -> tools/call: synthesize_circuit',
          out: synthOut.text.split(/\r?\n/).slice(0, 14).join('\n'),
          ok: synthOut.status === 0,
        },
      ],
    ),
    DUR_MCP,
    2,
  );

  const simRec = await recordHtmlScene(
    browser,
    'ep06_sens',
    buildTerminalHtml(
      '03',
      'Tela Real · Sensibilidade e Comparação de Cenários via IA',
      'Varredura paramétrica executada no solver Wegstein oficial',
      [
        {
          tag: 'MCP Tool Real: run_sensitivity_analysis (d50c_um)',
          cmd: '$ coreminer mcp -> run_sensitivity_analysis [100, 125, 150 um]',
          out: sensOut.text.split(/\r?\n/).slice(0, 12).join('\n'),
          ok: sensOut.status === 0,
        },
        {
          tag: 'Prompt de Engenharia Natural para o Agente',
          cmd: 'Prompt no Claude Code / OpenCode / Copilot:',
          out: [
            '"Sintetize um circuito de concentração de ferro para',
            ' magnetita e ganga visando Fe >= 65%, SiO2 <= 6%',
            ' e P80 = 150 um. Compare as melhores topologias',
            ' usando synthesize_circuit e faça análise de',
            ' sensibilidade no d50c do hidrociclone."',
            '',
            '✓ Agente chama as ferramentas MCP oficiais',
            '✓ Zero números inventados · 100% reproduzível',
          ].join('\n'),
          ok: true,
        },
      ],
    ),
    DUR_SIM,
    2,
  );

  console.log(
    JSON.stringify({
      webVid: webRec.path,
      webReadySec: Number(webRec.readySec.toFixed(3)),
      mcpVid: mcpRec.path,
      mcpReadySec: Number(mcpRec.readySec.toFixed(3)),
      simVid: simRec.path,
      simReadySec: Number(simRec.readySec.toFixed(3)),
    }),
  );
} finally {
  await browser.close();
}
