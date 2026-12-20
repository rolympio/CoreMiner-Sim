import assert from 'node:assert/strict';
import { spawn, type ChildProcess } from 'node:child_process';
import { createServer, request as httpRequest, type IncomingMessage, type Server } from 'node:http';
import { dirname, resolve } from 'node:path';
import { after, before, describe, it } from 'node:test';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(__dirname, '../../..');
const excelDir = resolve(repoRoot, 'integrations/excel');

const TARGET_PORT = 18781;
const PROXY_PORT = 18782;
const ALLOWED_ORIGIN = `http://127.0.0.1:${PROXY_PORT}`;

interface RawResponse {
  status: number;
  body: string;
  headers: Record<string, string | string[] | undefined>;
}

function sendRawRequest(options: {
  method: string;
  path: string;
  headers?: Record<string, string>;
  body?: string;
}): Promise<RawResponse> {
  return new Promise((resolvePromise, reject) => {
    const req = httpRequest(
      {
        hostname: '127.0.0.1',
        port: PROXY_PORT,
        method: options.method,
        path: options.path,
        headers: options.headers ?? {},
      },
      (res) => {
        let data = '';
        res.setEncoding('utf8');
        res.on('data', (chunk) => {
          data += chunk;
        });
        res.on('end', () => {
          resolvePromise({ status: res.statusCode ?? 0, body: data, headers: res.headers });
        });
      },
    );
    req.on('error', reject);
    if (options.body) {
      req.write(options.body);
    }
    req.end();
  });
}

describe('Segurança do proxy de desenvolvimento (integrations/excel/scripts/dev-server.mjs)', () => {
  let targetServer: Server;
  let proxyProc: ChildProcess;
  let targetHits = 0;
  let lastSeenOrigin: string | undefined;
  let lastSeenPath: string | undefined;

  before(async () => {
    targetServer = createServer((req: IncomingMessage, res) => {
      targetHits += 1;
      lastSeenOrigin = req.headers.origin;
      lastSeenPath = req.url;
      res.writeHead(200, { 'content-type': 'application/json' });
      res.end(JSON.stringify({ ok: true, path: req.url }));
    });
    await new Promise<void>((r) => targetServer.listen(TARGET_PORT, '127.0.0.1', r));

    proxyProc = spawn(process.execPath, [resolve(excelDir, 'scripts/dev-server.mjs')], {
      cwd: excelDir,
      windowsHide: true,
      env: {
        ...process.env,
        COREMINER_EXCEL_PORT: String(PROXY_PORT),
        COREMINER_API_URL: `http://127.0.0.1:${TARGET_PORT}`,
      },
      stdio: 'ignore',
    });

    let ready = false;
    for (let i = 0; i < 60; i += 1) {
      try {
        const res = await sendRawRequest({
          method: 'GET',
          path: '/taskpane.html',
          headers: { Host: `127.0.0.1:${PROXY_PORT}` },
        });
        if (res.status === 200) {
          ready = true;
          break;
        }
      } catch {
        // aguarda boot
      }
      await new Promise((r) => setTimeout(r, 150));
    }
    assert(ready, 'Proxy de desenvolvimento não iniciou');
  });

  after(() => {
    proxyProc?.kill();
    targetServer?.close();
  });

  it('rejeita Host inválido ou ausente inclusive em arquivos estáticos e /coreminer-api sem atingir destino', async () => {
    const beforeHits = targetHits;

    const badStatic = await sendRawRequest({
      method: 'GET',
      path: '/taskpane.html',
      headers: { Host: 'evil.example:3443' },
    });
    assert.equal(badStatic.status, 400);

    const badPortHost = await sendRawRequest({
      method: 'GET',
      path: '/coreminer-api/api/health',
      headers: { Host: '127.0.0.1:9999' },
    });
    assert.equal(badPortHost.status, 400);

    const badPrefixHost = await sendRawRequest({
      method: 'GET',
      path: '/coreminer-api/api/health',
      headers: { Host: `127.0.0.1.evil.example:${PROXY_PORT}` },
    });
    assert.equal(badPrefixHost.status, 400);

    assert.equal(targetHits, beforeHits, 'Requisições com Host inválido não podem chegar ao destino');
  });

  it('rejeita Origin externa, null, ausente em POST, porta incorreta e esquema divergente sem atingir destino', async () => {
    const beforeHits = targetHits;
    const body = JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'ping', params: {} });

    const cases: Array<{ label: string; headers: Record<string, string> }> = [
      {
        label: 'origem externa',
        headers: {
          Host: `127.0.0.1:${PROXY_PORT}`,
          Origin: 'https://evil.example',
          'Content-Type': 'application/json',
        },
      },
      {
        label: 'origem null',
        headers: {
          Host: `127.0.0.1:${PROXY_PORT}`,
          Origin: 'null',
          'Content-Type': 'application/json',
        },
      },
      {
        label: 'origem ausente em POST',
        headers: {
          Host: `127.0.0.1:${PROXY_PORT}`,
          'Content-Type': 'application/json',
        },
      },
      {
        label: 'porta incorreta',
        headers: {
          Host: `127.0.0.1:${PROXY_PORT}`,
          Origin: 'http://127.0.0.1:9999',
          'Content-Type': 'application/json',
        },
      },
      {
        label: 'esquema divergente (https em proxy http)',
        headers: {
          Host: `127.0.0.1:${PROXY_PORT}`,
          Origin: `https://127.0.0.1:${PROXY_PORT}`,
          'Content-Type': 'application/json',
        },
      },
      {
        label: 'host divergente entre Host e Origin',
        headers: {
          Host: `127.0.0.1:${PROXY_PORT}`,
          Origin: `http://localhost:${PROXY_PORT}`,
          'Content-Type': 'application/json',
        },
      },
      {
        label: 'substring/spoofing de origem',
        headers: {
          Host: `127.0.0.1:${PROXY_PORT}`,
          Origin: `http://127.0.0.1:${PROXY_PORT}.evil.example`,
          'Content-Type': 'application/json',
        },
      },
    ];

    for (const c of cases) {
      const res = await sendRawRequest({
        method: 'POST',
        path: '/coreminer-api/mcp',
        headers: c.headers,
        body,
      });
      assert.equal(res.status, 403, `Esperado HTTP 403 para ${c.label}, veio ${res.status}`);
      assert.equal(
        res.headers['access-control-allow-origin'],
        undefined,
        'Proxy não deve emitir CORS irrestrito',
      );
    }

    // Cabeçalhos X-Forwarded-Host / X-Forwarded-Proto nunca podem inferir/falsificar origem
    const xffSpoof = await sendRawRequest({
      method: 'POST',
      path: '/coreminer-api/mcp',
      headers: {
        Host: `127.0.0.1:${PROXY_PORT}`,
        Origin: 'https://evil.example',
        'X-Forwarded-Host': 'evil.example',
        'X-Forwarded-Proto': 'https',
        'Content-Type': 'application/json',
      },
      body,
    });
    assert.equal(xffSpoof.status, 403);

    // GET com Origin externa também deve ser rejeitado
    const badGetOrigin = await sendRawRequest({
      method: 'GET',
      path: '/coreminer-api/api/health',
      headers: { Host: `127.0.0.1:${PROXY_PORT}`, Origin: 'https://evil.example' },
    });
    assert.equal(badGetOrigin.status, 403);

    assert.equal(targetHits, beforeHits, 'Nenhuma requisição rejeitada por Origin pode atingir o destino');
  });

  it('bloqueia rotas administrativas/não permitidas e métodos não permitidos sem atingir destino', async () => {
    const beforeHits = targetHits;

    // Rota administrativa bloqueada
    const adminReload = await sendRawRequest({
      method: 'POST',
      path: '/coreminer-api/api/user-models/reload',
      headers: {
        Host: `127.0.0.1:${PROXY_PORT}`,
        Origin: ALLOWED_ORIGIN,
        'Content-Type': 'application/json',
      },
      body: '{}',
    });
    assert.equal(adminReload.status, 403);

    // Rota arbitrária não listada
    const unknownRoute = await sendRawRequest({
      method: 'GET',
      path: '/coreminer-api/api/user-models',
      headers: { Host: `127.0.0.1:${PROXY_PORT}`, Origin: ALLOWED_ORIGIN },
    });
    assert.equal(unknownRoute.status, 403);

    // Query string / path traversal em rota não permitida
    const traversal = await sendRawRequest({
      method: 'POST',
      path: '/coreminer-api/mcp/../api/user-models/reload',
      headers: { Host: `127.0.0.1:${PROXY_PORT}`, Origin: ALLOWED_ORIGIN },
      body: '{}',
    });
    assert.equal(traversal.status, 403);

    // Método não permitido em rota permitida (GET /mcp, DELETE /api/health, OPTIONS /mcp)
    const getMcp = await sendRawRequest({
      method: 'GET',
      path: '/coreminer-api/mcp',
      headers: { Host: `127.0.0.1:${PROXY_PORT}`, Origin: ALLOWED_ORIGIN },
    });
    assert.equal(getMcp.status, 405);

    const deleteHealth = await sendRawRequest({
      method: 'DELETE',
      path: '/coreminer-api/api/health',
      headers: { Host: `127.0.0.1:${PROXY_PORT}`, Origin: ALLOWED_ORIGIN },
    });
    assert.equal(deleteHealth.status, 405);

    // Content-Length acima do teto de 5 MB -> 413 antes de encaminhar
    const tooLarge = await sendRawRequest({
      method: 'POST',
      path: '/coreminer-api/mcp',
      headers: {
        Host: `127.0.0.1:${PROXY_PORT}`,
        Origin: ALLOWED_ORIGIN,
        'Content-Type': 'application/json',
        'Content-Length': '6000000',
      },
    });
    assert.equal(tooLarge.status, 413);

    assert.equal(targetHits, beforeHits, 'Rotas/métodos/tamanhos rejeitados não podem atingir o destino');
  });

  it('encaminha apenas rotas/métodos permitidos com mesma origem exata e repassa Origin validado', async () => {
    const beforeHits = targetHits;

    // GET permitido sem Origin (leitura local /api/health)
    const okHealth = await sendRawRequest({
      method: 'GET',
      path: '/coreminer-api/api/health',
      headers: { Host: `127.0.0.1:${PROXY_PORT}` },
    });
    assert.equal(okHealth.status, 200);
    assert.equal(lastSeenPath, '/api/health');

    // POST permitido com Origin exato de mesma origem
    const okMcp = await sendRawRequest({
      method: 'POST',
      path: '/coreminer-api/mcp',
      headers: {
        Host: `127.0.0.1:${PROXY_PORT}`,
        Origin: ALLOWED_ORIGIN,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'ping', params: {} }),
    });
    assert.equal(okMcp.status, 200);
    assert.equal(lastSeenPath, '/mcp');
    assert.equal(lastSeenOrigin, ALLOWED_ORIGIN);
    assert.equal(targetHits, beforeHits + 2);
  });

  it('recusa configuração de destino COREMINER_API_URL não-loopback na inicialização', async () => {
    const badProc = spawn(process.execPath, [resolve(excelDir, 'scripts/dev-server.mjs')], {
      cwd: excelDir,
      windowsHide: true,
      env: {
        ...process.env,
        COREMINER_EXCEL_PORT: String(PROXY_PORT + 5),
        COREMINER_API_URL: 'https://evil.example:8443',
      },
      stdio: 'pipe',
    });
    const code = await Promise.race([
      new Promise<number | null>((res) => badProc.on('exit', res)),
      new Promise<number | null>((res) =>
        setTimeout(() => {
          badProc.kill();
          res(0);
        }, 3000),
      ),
    ]);
    assert.notEqual(code, 0, 'Proxy deve encerrar com erro ao receber destino não-loopback');
  });

  it('valida regras exatas de origens HTTPS vs HTTP sem curingas', async () => {
    const mod = await import('../../../integrations/excel/scripts/dev-server.mjs');
    const httpsOrigins = mod.buildAllowedOrigins(3443, 'https');
    assert(httpsOrigins.has('https://localhost:3443'));
    assert(httpsOrigins.has('https://127.0.0.1:3443'));
    assert(!httpsOrigins.has('http://localhost:3443'));
    assert(!httpsOrigins.has('https://localhost:3444'));
    assert(!httpsOrigins.has('*'));
    assert.throws(() => mod.validateBackendUrl('http://user:pass@127.0.0.1:8000'));
    assert.throws(() => mod.validateBackendUrl('http://127.0.0.1:8000/subpath'));
  });
});
