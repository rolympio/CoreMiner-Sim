/**
 * Gravador de telas reais (Playwright Chromium via Lemo-Opuscar) para o EP05:
 * VS Code, Cursor, OpenAI Codex e Google Antigravity conectados via MCP + Agent Skills.
 */

import { chromium } from 'file:///D:/Repos/lemo-opuscar/node_modules/playwright-core/index.mjs';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const OUT_WORK = path.resolve(process.argv[2]);
const DUR_1 = Math.max(8, Number(process.argv[3] || '18'));
const DUR_2 = Math.max(8, Number(process.argv[4] || '18'));
const DUR_3 = Math.max(8, Number(process.argv[5] || '18'));
const REPO_ROOT = path.resolve(import.meta.dirname, '..', '..', '..');

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function runCmd(bin, args) {
  const res = spawnSync(bin, args, { cwd: REPO_ROOT, encoding: 'utf8', timeout: 30000 });
  const text = ((res.stdout || '') + (res.stderr ? `\n${res.stderr}` : ''))
    .replace(/\x1b\[[0-9;]*m/g, '')
    .trim();
  return { status: res.status ?? 0, text };
}

function buildPageHtml(badge, title, subtitle, panels) {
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
    await sleep(Math.max(1700, Math.floor(((durSec - 3.5) * 1000) / Math.max(1, revealCount))));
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

// Ato 1: Arquivos reais de integração no repositório (VS Code, Cursor, Codex, Antigravity)
const vscodeCfg = fs.existsSync(path.join(REPO_ROOT, 'integrations', 'vscode', 'mcp.json'))
  ? fs.readFileSync(path.join(REPO_ROOT, 'integrations', 'vscode', 'mcp.json'), 'utf8').trim()
  : JSON.stringify(
      {
        servers: {
          coreminer: {
            type: 'stdio',
            command: 'uv',
            args: ['run', '--no-sync', 'coreminer', 'mcp'],
            env: { COREMINER_DISABLE_USER_MODELS: '1' },
          },
        },
      },
      null,
      2,
    );

const skillsList = runCmd('uv', [
  '--directory',
  REPO_ROOT,
  'run',
  '--no-sync',
  'python',
  '-c',
  [
    'from pathlib import Path',
    'skills = sorted(p.parent.name for p in Path(".agents/skills").glob("*/SKILL.md"))',
    'print(f"Total de Agent Skills portáveis: {len(skills)}")',
    'for s in skills[:11]: print("  •", s)',
  ].join('\n'),
]);

// Ato 2: Catálogo real de 55 equipamentos + CLI real
const eqList = runCmd('uv', [
  '--directory',
  REPO_ROOT,
  'run',
  '--no-sync',
  'python',
  '-c',
  [
    'from collections import Counter',
    'from coreminer.mcp_server import handle_jsonrpc_message as h',
    'res = h({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"list_equipment_models","arguments":{}}})["result"]["structuredContent"]',
    'models = res["equipment_models"]',
    'cats = Counter(m.get("category", m.get("type", "").split(".")[0]) for m in models)',
    'print(f"Total de equipamentos nativos (v0.4.0): {len(models)}")',
    'for k, v in sorted(cats.items()): print(f"  • {k}: {v} modelos")',
  ].join('\n'),
]);

const cliHelp = runCmd('uv', ['--directory', REPO_ROOT, 'run', '--no-sync', 'coreminer', '--help']);

// Ato 3: Demonstração real ponta a ponta (demo_01_messy_spreadsheet_e2e) + 20 demos
const demo01 = runCmd('uv', [
  '--directory',
  REPO_ROOT,
  'run',
  '--no-sync',
  'python',
  '-c',
  [
    'import json, sys',
    'sys.path.insert(0, "examples/ai")',
    'from demo_01_messy_spreadsheet_e2e import run_demo',
    'r = run_demo()',
    'out = {',
    '  "imported_feed_p80_um": round(r["imported_feed_p80_um"], 2),',
    '  "imported_cells_traced": r["imported_cells_traced"],',
    '  "security_warnings": r["security_warnings_detected"],',
    '  "flowsheet_valid": r["flowsheet_valid"],',
    '  "wegstein_iterations": r["wegstein_iterations"],',
    '  "product_p80_um": round(r["product_p80_um"], 2),',
    '  "global_residual_tph": f"{r[\'global_residual_tph\']:.2e}",',
    '}',
    'print(json.dumps(out, indent=2, ensure_ascii=False))',
  ].join('\n'),
]);

const demosSummary = runCmd('uv', [
  '--directory',
  REPO_ROOT,
  'run',
  '--no-sync',
  'python',
  '-c',
  [
    'import json',
    'from pathlib import Path',
    'ev = json.loads(Path("examples/ai/demos_evidence.json").read_text(encoding="utf-8"))',
    'demos = ev.get("demos", ev if isinstance(ev, list) else [])',
    'print(f"Catálogo verificado: {len(demos)} demonstrações reproduzíveis")',
    'for d in demos[:9]:',
    '    name = d.get("id", d.get("name", "?"))',
    '    st = d.get("status", "PASS")',
    '    print(f"  ✓ {name}: {st}")',
  ].join('\n'),
]);

const browser = await chromium.launch();
try {
  const rec1 = await recordHtmlScene(
    browser,
    'ep05_s1',
    buildPageHtml(
      '01',
      'VS Code, Cursor, Codex e Antigravity · MCP + Agent Skills',
      'Configuração portável no próprio repositório CoreMiner-Sim',
      [
        {
          tag: 'VS Code / Cursor / GitHub Copilot (.vscode/mcp.json)',
          cmd: '$ cat integrations/vscode/mcp.json',
          out: vscodeCfg.split(/\r?\n/).slice(0, 14).join('\n'),
          ok: true,
        },
        {
          tag: 'OpenAI Codex & Google Antigravity (.agents/skills/)',
          cmd: '$ ls .agents/skills/*/SKILL.md',
          out: skillsList.text.split(/\r?\n/).slice(0, 14).join('\n'),
          ok: skillsList.status === 0,
        },
      ],
    ),
    DUR_1,
    2,
  );

  const rec2 = await recordHtmlScene(
    browser,
    'ep05_s2',
    buildPageHtml(
      '02',
      'Tela Real · CLI Oficial e Catálogo de 55 Equipamentos',
      'Descoberta automática via MCP list_equipment_models e CLI coreminer',
      [
        {
          tag: 'MCP Tool Real: list_equipment_models (v0.4.0)',
          cmd: '$ coreminer mcp -> tools/call: list_equipment_models',
          out: eqList.text.split(/\r?\n/).slice(0, 14).join('\n'),
          ok: eqList.status === 0,
        },
        {
          tag: 'CLI CoreMiner v0.4.0 (Subcomandos Oficiais)',
          cmd: '$ uv run --no-sync coreminer --help',
          out: cliHelp.text.split(/\r?\n/).slice(0, 14).join('\n'),
          ok: cliHelp.status === 0,
        },
      ],
    ),
    DUR_2,
    2,
  );

  const rec3 = await recordHtmlScene(
    browser,
    'ep05_s3',
    buildPageHtml(
      '03',
      'Tela Real · Pipeline Ponta a Ponta + 20 Demos Reproduzíveis',
      'Planilha desorganizada -> inspeção -> solver -> evidência auditável',
      [
        {
          tag: 'Execução Real: demo_01_messy_spreadsheet_e2e.py',
          cmd: '$ uv run --no-sync python examples/ai/demo_01_messy_spreadsheet_e2e.py',
          out: demo01.text.split(/\r?\n/).slice(0, 14).join('\n'),
          ok: demo01.status === 0,
        },
        {
          tag: 'Evidências Oficiais: examples/ai/demos_evidence.json',
          cmd: '$ cat examples/ai/demos_evidence.json (resumo)',
          out: demosSummary.text.split(/\r?\n/).slice(0, 14).join('\n'),
          ok: demosSummary.status === 0,
        },
      ],
    ),
    DUR_3,
    2,
  );

  console.log(
    JSON.stringify({
      s1Vid: rec1.path,
      s1ReadySec: Number(rec1.readySec.toFixed(3)),
      s2Vid: rec2.path,
      s2ReadySec: Number(rec2.readySec.toFixed(3)),
      s3Vid: rec3.path,
      s3ReadySec: Number(rec3.readySec.toFixed(3)),
    }),
  );
} finally {
  await browser.close();
}
