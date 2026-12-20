/**
 * Servidor de desenvolvimento local (HTTPS quando .certs/localhost.pem + localhost-key.pem
 * existem, ou HTTP fallback explícito) para o suplemento Excel CoreMiner-Sim.
 *
 * Inclui proxy reverso de mesma origem `/coreminer-api/* -> http://127.0.0.1:8000/*`
 * para evitar bloqueios de CORS/Mixed Content no WebView2 do Excel sem enfraquecer
 * as proteções de Host/Origin do backend Python oficial.
 */

import { existsSync, readFileSync } from 'node:fs';
import { createServer as createHttpServer, request as httpRequest } from 'node:http';
import { createServer as createHttpsServer } from 'node:https';
import { dirname, extname, normalize, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const rootDir = resolve(__dirname, '..');
const distDir = resolve(rootDir, 'dist');

const PORT = Number(process.env.COREMINER_EXCEL_PORT ?? '3443');
const BACKEND_URL = new URL(process.env.COREMINER_API_URL ?? 'http://127.0.0.1:8000');

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.png': 'image/png',
  '.json': 'application/json; charset=utf-8',
  '.map': 'application/json; charset=utf-8',
};

function proxyToCoreMiner(req, res, targetPath) {
  const proxyReq = httpRequest(
    {
      hostname: BACKEND_URL.hostname,
      port: Number(BACKEND_URL.port || 80),
      path: targetPath,
      method: req.method,
      headers: {
        'content-type': req.headers['content-type'] ?? 'application/json',
        ...(req.headers.authorization ? { authorization: req.headers.authorization } : {}),
        host: `${BACKEND_URL.hostname}:${BACKEND_URL.port || 80}`,
      },
    },
    (proxyRes) => {
      res.writeHead(proxyRes.statusCode ?? 502, {
        'content-type': proxyRes.headers['content-type'] ?? 'application/json',
        'x-content-type-options': 'nosniff',
      });
      proxyRes.pipe(res);
    },
  );
  proxyReq.on('error', (err) => {
    res.writeHead(502, { 'content-type': 'application/json; charset=utf-8' });
    res.end(
      JSON.stringify({
        message: `Backend CoreMiner indisponível em ${BACKEND_URL.origin}: ${err.message}`,
      }),
    );
  });
  req.pipe(proxyReq);
}

function handleRequest(req, res) {
  const reqUrl = new URL(req.url ?? '/', `http://localhost:${PORT}`);
  if (reqUrl.pathname.startsWith('/coreminer-api/')) {
    const stripped = reqUrl.pathname.slice('/coreminer-api'.length) + reqUrl.search;
    proxyToCoreMiner(req, res, stripped);
    return;
  }

  const safePath = normalize(reqUrl.pathname === '/' ? '/taskpane.html' : reqUrl.pathname).replace(
    /^(\.\.(\/|\\|$))+/,
    '',
  );
  const fullPath = resolve(distDir, `.${safePath}`);
  if (!fullPath.startsWith(distDir) || !existsSync(fullPath)) {
    res.writeHead(404, { 'content-type': 'text/plain; charset=utf-8' });
    res.end('Arquivo não encontrado. Execute "npm run build" em integrations/excel/.');
    return;
  }
  const ext = extname(fullPath).toLowerCase();
  res.writeHead(200, {
    'content-type': MIME_TYPES[ext] ?? 'application/octet-stream',
    'x-content-type-options': 'nosniff',
    'cache-control': 'no-store',
  });
  res.end(readFileSync(fullPath));
}

const certFile = resolve(rootDir, '.certs/localhost.pem');
const keyFile = resolve(rootDir, '.certs/localhost-key.pem');

if (existsSync(certFile) && existsSync(keyFile)) {
  const server = createHttpsServer(
    { cert: readFileSync(certFile), key: readFileSync(keyFile) },
    handleRequest,
  );
  server.listen(PORT, '127.0.0.1', () => {
    console.log(
      `CoreMiner Excel Add-in HTTPS dev server ativo em https://localhost:${PORT}/taskpane.html (proxy -> ${BACKEND_URL.origin})`,
    );
  });
} else {
  const server = createHttpServer(handleRequest);
  server.listen(PORT, '127.0.0.1', () => {
    console.warn(
      `AVISO: certificados .certs/localhost.pem não encontrados. Servidor iniciado em HTTP (http://127.0.0.1:${PORT}/taskpane.html) apenas para pré-visualização em navegador; o Excel Desktop exige HTTPS.`,
    );
  });
}
