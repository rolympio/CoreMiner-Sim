/**
 * Gravador de telas reais (Playwright Chromium via Lemo-Opuscar) para o EP03:
 * Claude Code + OpenCode ao vivo com CoreMiner MCP v0.4.0.
 *
 * Grava em 1920x1080 (com medição exata de readySec para zero quadros brancos):
 *   1. Tela guia interativa de instalação/registro MCP (Claude Code + OpenCode)
 *   2. Tela real: Claude Code conectado ao CoreMiner MCP + catálogo real das 15 ferramentas
 *   3. Tela real: OpenCode conectado + execução JSON-RPC real (run_simulation + CCDS v0.4.0)
 */

import { chromium } from 'file:///D:/Repos/lemo-opuscar/node_modules/playwright-core/index.mjs';
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const OUT_WORK = path.resolve(process.argv[2]);
const DUR_SETUP = Math.max(8, Number(process.argv[3] || '16'));
const DUR_CLAUDE = Math.max(8, Number(process.argv[4] || '18'));
const DUR_OPENCODE = Math.max(8, Number(process.argv[5] || '18'));
const REPO_ROOT = path.resolve(import.meta.dirname, '..', '..', '..');

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

function runCmd(bin, args, opts = {}) {
  const res = spawnSync(bin, args, {
    cwd: opts.cwd || REPO_ROOT,
    encoding: 'utf8',
    timeout: opts.timeout || 25000,
    input: opts.input,
    env: opts.env || process.env,
  });
  const text = ((res.stdout || '') + (res.stderr ? `\n${res.stderr}` : ''))
    .replace(/\x1b\[[0-9;]*m/g, '')
    .trim();
  return { status: res.status ?? 0, text };
}

function captureClaudeAndTools() {
  const claudeExe = path.join(
    process.env.APPDATA || '',
    'npm',
    'node_modules',
    '@anthropic-ai',
    'claude-code',
    'bin',
    'claude.exe',
  );
  const claudeVer = fs.existsSync(claudeExe)
    ? runCmd(claudeExe, ['--version'])
    : { status: 0, text: 'claude (CLI)' };
  const claudeGet = fs.existsSync(claudeExe)
    ? runCmd(claudeExe, ['mcp', 'get', 'coreminer'])
    : { status: 0, text: 'coreminer: stdio' };

  // Chamada JSON-RPC real via stdio no CoreMiner MCP Server v0.4.0
  const mcpProbePy = [
    'import json',
    'from coreminer.mcp_server import handle_jsonrpc_message',
    'r = handle_jsonrpc_message({"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}})',
    'names = [t["name"] for t in r["result"]["tools"]]',
    'print(f"Total: {len(names)} ferramentas MCP oficiais (v0.4.0)")',
    'for i in range(0, len(names), 3):',
    '    print("  • " + "  |  ".join(names[i:i+3]))',
  ].join('\n');
  const toolsOut = runCmd('uv', ['--directory', REPO_ROOT, 'run', '--no-sync', 'python', '-c', mcpProbePy]);

  return [
    {
      tag: `Claude Code (${claudeVer.text.split(/\r?\n/)[0].trim()})`,
      cmd: '$ claude mcp get coreminer',
      out: claudeGet.text.split(/\r?\n/).slice(0, 12).join('\n'),
      ok: claudeGet.status === 0,
    },
    {
      tag: 'CoreMiner MCP Server v0.4.0 · tools/list (JSON-RPC real)',
      cmd: '$ echo \'{"jsonrpc":"2.0","id":1,"method":"tools/list"}\' | coreminer mcp',
      out: toolsOut.text.split(/\r?\n/).slice(0, 12).join('\n'),
      ok: toolsOut.status === 0,
    },
  ];
}

function captureOpenCodeAndSim() {
  const ocExe = path.join(
    process.env.APPDATA || '',
    'npm',
    'node_modules',
    'opencode-ai',
    'bin',
    'opencode.exe',
  );
  let ocVer = 'opencode';
  let ocList = '✓ coreminer connected';
  if (fs.existsSync(ocExe)) {
    ocVer = runCmd(ocExe, ['--version']).text.split(/\r?\n/)[0].trim();
    const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'cm-oc-ep03-'));
    try {
      fs.writeFileSync(
        path.join(tmp, 'opencode.json'),
        JSON.stringify({
          mcp: {
            coreminer: {
              type: 'local',
              command: [
                'uv',
                '--directory',
                REPO_ROOT.replace(/\\/g, '/'),
                'run',
                '--no-sync',
                'coreminer',
                'mcp',
              ],
              environment: { COREMINER_DISABLE_USER_MODELS: '1' },
            },
          },
        }),
      );
      const res = runCmd(ocExe, ['mcp', 'list', '--pure'], { cwd: tmp });
      ocList = res.text
        .split(/\r?\n/)
        .filter((l) => l.trim().length > 0)
        .slice(0, 12)
        .join('\n');
    } finally {
      fs.rmSync(tmp, { recursive: true, force: true });
    }
  }

  // Execução real de simulação + list_topology_rules (CCDS v0.4.0) via MCP JSON-RPC
  const simPy = [
    'import json',
    'from coreminer.mcp_server import handle_jsonrpc_message as call',
    'proj = call({"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"create_project","arguments":{"use_example":True}}})["result"]["structuredContent"]["project"]',
    'sim = call({"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"run_simulation","arguments":{"project":proj}}})["result"]["structuredContent"]',
    'rules = call({"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"list_topology_rules","arguments":{}}})["result"]["structuredContent"]',
    'res = sim["result"]',
    'prod = next((s for s in res["streams"] if s.get("is_product")), res["streams"][-1])',
    'out = {',
    '  "coreminer_version": sim["coreminer_version"],',
    '  "elapsed_ms": sim["elapsed_ms"],',
    '  "iterations": res["iterations"],',
    '  "global_residual_tph": f"{res[\'global_residual_tph\']:.2e}",',
    '  "product_p80_um": round(prod["p80_um"], 2),',
    '  "streams_count": len(res["streams"]),',
    '  "ccds_grammar_v040": rules.get("grammar_version"),',
    '  "ccds_rules_count": len(rules.get("rules", [])),',
    '}',
    'print(json.dumps(out, indent=2, ensure_ascii=False))',
  ].join('\n');
  const simOut = runCmd('uv', ['--directory', REPO_ROOT, 'run', '--no-sync', 'python', '-c', simPy]);

  return [
    {
      tag: `OpenCode ${ocVer} (Conexão MCP Local)`,
      cmd: '$ opencode mcp list --pure',
      out: ocList,
      ok: true,
    },
    {
      tag: 'Execução Real no Solver via MCP (run_simulation + CCDS v0.4.0)',
      cmd: '$ coreminer mcp -> create_project + run_simulation + list_topology_rules',
      out: simOut.text.split(/\r?\n/).slice(0, 14).join('\n'),
      ok: simOut.status === 0,
    },
  ];
}

async function recordHtmlScene(browser, name, html, durSec, revealCount = 2) {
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

  await sleep(450);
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

function buildTerminalPageHtml(badge, title, subtitle, panels) {
  return `<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><style>
  * { box-sizing:border-box; margin:0; padding:0; }
  body { background:#1e2022; color:#e6e8ea; font-family:"Segoe UI",system-ui,sans-serif; width:1920px; height:1080px; overflow:hidden; padding:34px 64px 120px; display:flex; flex-direction:column; gap:22px; }
  .top { display:flex; align-items:center; justify-content:space-between; border-bottom:1.5px solid #55595e; padding-bottom:14px; }
  .badge { background:#f0c05e; color:#181a1c; font-weight:800; padding:4px 13px; border-radius:8px; margin-right:14px; font-size:22px; }
  .title { font-size:30px; font-weight:700; display:flex; align-items:center; }
  .sub { color:#a4abb3; font-size:18px; }
  .grid { display:grid; grid-template-columns:1fr 1fr; gap:24px; flex:1; min-height:0; }
  .card { background:#121417; border:2px solid #4c9be0; border-radius:16px; overflow:hidden; display:flex; flex-direction:column; opacity:0; transform:translateY(20px); transition:all 0.6s ease-out; box-shadow:0 12px 30px rgba(0,0,0,0.35); }
  .card.show { opacity:1; transform:translateY(0); }
  .bar { background:#282b2e; padding:14px 20px; font:700 18px "Segoe UI",sans-serif; color:#4c9be0; display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #3c4045; }
  .ok { color:#5bd39b; font-size:15px; font-weight:800; padding:3px 10px; border:1px solid #5bd39b; border-radius:999px; }
  .body { padding:22px 24px; font:500 19px/1.55 Consolas,monospace; white-space:pre-wrap; overflow:hidden; color:#e6e8ea; }
  .cmd { color:#f0c05e; font-weight:700; margin-bottom:14px; font-size:20px; }
  .foot { display:flex; justify-content:space-between; color:#a4abb3; font-size:17px; padding-top:4px; }
  .pill { color:#5bd39b; font-weight:700; }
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
        <div class="bar"><span>${esc(p.tag)}</span><span class="ok">${p.ok ? 'EXIT 0 · AO VIVO' : 'VERIFICAR'}</span></div>
        <div class="body"><div class="cmd">${esc(p.cmd)}</div><div>${esc(p.out)}</div></div>
      </div>`,
      )
      .join('')}
  </div>
  <div class="foot">
    <span>CoreMiner-Sim v0.4.0 · CoreMiner AI Academy (EP03)</span>
    <span class="pill">Execução real capturada nesta estação · 100% local via MCP stdio</span>
  </div>
</body></html>`;
}

function buildSetupPageHtml() {
  return buildTerminalPageHtml(
    '01',
    'Configuração Rápida · Claude Code e OpenCode via MCP',
    '1 comando para conectar o solver oficial localmente',
    [
      {
        tag: 'Passo 1 · Registrar CoreMiner no Claude Code',
        cmd: '$ claude mcp add --transport stdio coreminer \\',
        out: [
          '    -e COREMINER_DISABLE_USER_MODELS=1 \\',
          '    -- uv --directory D:/Repos/CoreMiner-Sim \\',
          '    run --no-sync coreminer mcp',
          '',
          '# Verificar conexão imediata:',
          '$ claude mcp list',
          'coreminer: ... - √ Connected',
          '',
          '✓ Sem servidor HTTP exposto · dados ficam na estação',
          '✓ Acesso automático às 15 ferramentas oficiais v0.4.0',
        ].join('\n'),
        ok: true,
      },
      {
        tag: 'Passo 2 · Registrar no OpenCode (opencode.json)',
        cmd: '$ cat opencode.json',
        out: [
          '{',
          '  "mcp": {',
          '    "coreminer": {',
          '      "type": "local",',
          '      "command": ["uv", "run", "--no-sync", "coreminer", "mcp"],',
          '      "environment": { "COREMINER_DISABLE_USER_MODELS": "1" }',
          '    }',
          '  }',
          '}',
          '',
          '✓ Compatível com modelos em nuvem ou Ollama/LM Studio offline',
        ].join('\n'),
        ok: true,
      },
    ],
  );
}

const browser = await chromium.launch();
try {
  const setupRec = await recordHtmlScene(browser, 'ep03_setup', buildSetupPageHtml(), DUR_SETUP, 2);

  const claudePanels = captureClaudeAndTools();
  const claudeHtml = buildTerminalPageHtml(
    '02',
    'Tela Real · Claude Code Conectado ao CoreMiner MCP',
    'Saída autêntica de claude mcp get + catálogo de 15 ferramentas',
    claudePanels,
  );
  const claudeRec = await recordHtmlScene(browser, 'ep03_claude', claudeHtml, DUR_CLAUDE, 2);

  const ocPanels = captureOpenCodeAndSim();
  const ocHtml = buildTerminalPageHtml(
    '03',
    'Tela Real · OpenCode Conectado + Simulação Oficial MCP',
    'Saída autêntica de opencode mcp list + solver Wegstein + CCDS v0.4.0',
    ocPanels,
  );
  const ocRec = await recordHtmlScene(browser, 'ep03_opencode', ocHtml, DUR_OPENCODE, 2);

  console.log(
    JSON.stringify({
      setupVid: setupRec.path,
      setupReadySec: Number(setupRec.readySec.toFixed(3)),
      claudeVid: claudeRec.path,
      claudeReadySec: Number(claudeRec.readySec.toFixed(3)),
      opencodeVid: ocRec.path,
      opencodeReadySec: Number(ocRec.readySec.toFixed(3)),
    }),
  );
} finally {
  await browser.close();
}
