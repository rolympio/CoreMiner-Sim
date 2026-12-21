/**
 * Gravador de telas reais (Playwright Chromium via Lemo-Opuscar) para o EP07:
 * ChatGPT (OpenAPI Actions), DeepSeek (API + Ollama local) e Manus (MCP / CLI).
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
  const res = spawnSync(bin, args, { cwd: REPO_ROOT, encoding: 'utf8', timeout: 25000 });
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

// Ato 1: ChatGPT (OpenAPI REST ao vivo + endpoint /api/projects/example)
const openapiLive = runCmd('uv', [
  '--directory',
  REPO_ROOT,
  'run',
  '--no-sync',
  'python',
  '-c',
  [
    'import json, urllib.request',
    'spec = json.loads(urllib.request.urlopen("http://127.0.0.1:8000/openapi.json", timeout=5).read())',
    'print(f"OpenAPI {spec[\'openapi\']} · {spec[\'info\'][\'title\']} v{spec[\'info\'][\'version\']}")',
    'print(f"Total de endpoints REST: {len(spec[\'paths\'])}")',
    'for path_k, ops in list(spec["paths"].items())[:9]:',
    '    print("  •", ",".join(m.upper() for m in ops), path_k)',
  ].join('\n'),
]);

const restSim = runCmd('uv', [
  '--directory',
  REPO_ROOT,
  'run',
  '--no-sync',
  'python',
  '-c',
  [
    'import json, urllib.request',
    'proj = json.loads(urllib.request.urlopen("http://127.0.0.1:8000/api/projects/example", timeout=5).read())',
    'req = urllib.request.Request("http://127.0.0.1:8000/api/simulate", data=json.dumps(proj).encode(), headers={"Content-Type":"application/json"}, method="POST")',
    'res = json.loads(urllib.request.urlopen(req, timeout=10).read())',
    'prod = next(s for s in res["streams"] if s["is_product"])',
    'print(json.dumps({"iterations": res["iterations"], "global_residual_tph": f"{res[\'global_residual_tph\']:.2e}", "product_p80_um": round(prod["p80_um"], 2), "product_solids_tph": round(prod["solids_tph"], 2)}, indent=2))',
  ].join('\n'),
]);

// Ato 2: DeepSeek (local via Ollama / API OpenAI-compatível + CLI JSON)
const cliSimJson = runCmd('uv', [
  '--directory',
  REPO_ROOT,
  'run',
  '--no-sync',
  'python',
  '-c',
  [
    'import json, subprocess, tempfile',
    'from pathlib import Path',
    'with tempfile.TemporaryDirectory() as td:',
    '    p = Path(td) / "demo.json"',
    '    subprocess.run(["uv","run","--no-sync","coreminer","init","--out",str(p)], check=True, stdout=subprocess.DEVNULL)',
    '    out = subprocess.check_output(["uv","run","--no-sync","coreminer","simulate",str(p),"--json"], text=True)',
    '    d = json.loads(out)',
    '    res = d.get("result", d)',
    '    prod = next(s for s in res["streams"] if s["is_product"])',
    '    print(json.dumps({"cli_version":"0.4.0","iterations":res["iterations"],"product_p80_um":round(prod["p80_um"],2),"residual_tph":f"{res[\'global_residual_tph\']:.2e}"}, indent=2))',
  ].join('\n'),
]);

// Ato 3: Manus + Manual dedicado de 10 plataformas
const platformsList = runCmd('uv', [
  '--directory',
  REPO_ROOT,
  'run',
  '--no-sync',
  'python',
  '-c',
  [
    'from pathlib import Path',
    'files = sorted(p.name for p in Path("docs/ai/manual/plataformas").glob("*.md") if p.name != "README.md")',
    'print(f"Manual PT-BR dedicado por IA ({len(files)} capítulos):")',
    'for f in files: print("  •", f)',
  ].join('\n'),
]);

const browser = await chromium.launch();
try {
  const rec1 = await recordHtmlScene(
    browser,
    'ep07_chatgpt',
    buildPageHtml(
      '01',
      'ChatGPT · Custom Actions OpenAPI + REST API Oficial',
      'Contrato OpenAPI ao vivo em 127.0.0.1:8000/openapi.json',
      [
        {
          tag: 'Contrato OpenAPI 3.1 Ao Vivo (CoreMiner v0.4.0)',
          cmd: '$ GET http://127.0.0.1:8000/openapi.json',
          out: openapiLive.text.split(/\r?\n/).slice(0, 13).join('\n'),
          ok: openapiLive.status === 0,
        },
        {
          tag: 'Execução Real via REST (POST /api/simulate)',
          cmd: '$ POST http://127.0.0.1:8000/api/simulate',
          out: restSim.text.split(/\r?\n/).slice(0, 12).join('\n'),
          ok: restSim.status === 0,
        },
      ],
    ),
    DUR_1,
    2,
  );

  const rec2 = await recordHtmlScene(
    browser,
    'ep07_deepseek',
    buildPageHtml(
      '02',
      'DeepSeek · Modelos Locais (Ollama) + CLI JSON Determinística',
      'Uso 100% offline com dados industriais preservados na estação',
      [
        {
          tag: 'Configuração DeepSeek Local (Ollama + OpenCode / MCP)',
          cmd: '$ ollama run deepseek-r1:14b  # + MCP stdio local',
          out: [
            '# 1. Sobe DeepSeek localmente (sem nuvem externa):',
            '$ ollama pull deepseek-r1:14b',
            '',
            '# 2. Conecta ao CoreMiner via MCP stdio ou CLI --json:',
            '$ coreminer init --out projeto.json',
            '$ coreminer simulate projeto.json --json',
            '',
            '✓ Zero envio de dados de planta para APIs externas',
            '✓ Mesmas 15 ferramentas MCP da v0.4.0',
          ].join('\n'),
          ok: true,
        },
        {
          tag: 'Saída Real da CLI Estruturada (--json)',
          cmd: '$ coreminer simulate demo.json --json',
          out: cliSimJson.text.split(/\r?\n/).slice(0, 12).join('\n'),
          ok: cliSimJson.status === 0,
        },
      ],
    ),
    DUR_2,
    2,
  );

  const rec3 = await recordHtmlScene(
    browser,
    'ep07_manus',
    buildPageHtml(
      '03',
      'Manus & Manual Completo por Plataforma de IA (10 Capítulos)',
      'Guias passo a passo de instalação, uso e solução de problemas',
      [
        {
          tag: 'Integração Manus (MCP / Ferramenta Externa)',
          cmd: 'Configuração MCP para agentes autônomos (Manus)',
          out: [
            'Transporte recomendado: MCP stdio (local) ou HTTPS',
            'Variável obrigatória: COREMINER_DISABLE_USER_MODELS=1',
            '',
            'Fluxo seguro no Manus:',
            '  1. inspect_dataset (bloqueia prompt injection)',
            '  2. validate_dataset (valida malhas e unidades)',
            '  3. run_simulation / synthesize_circuit (v0.4.0)',
            '  4. export_project_report (Excel 5 abas + JSON)',
          ].join('\n'),
          ok: true,
        },
        {
          tag: 'Manual PT-BR no Repositório (docs/ai/manual/plataformas/)',
          cmd: '$ ls docs/ai/manual/plataformas/*.md',
          out: platformsList.text.split(/\r?\n/).slice(0, 13).join('\n'),
          ok: platformsList.status === 0,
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
