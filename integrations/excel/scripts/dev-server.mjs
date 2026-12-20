/**
 * Servidor exclusivo de desenvolvimento local (loopback 127.0.0.1) para o suplemento
 * Excel CoreMiner-Sim, com proxy reverso restrito de mesma origem:
 * `/coreminer-api/* -> http://127.0.0.1:<porta-backend>/*`.
 *
 * Controles de segurança obrigatórios no ingresso do proxy (antes de encaminhar):
 * 1. Escuta exclusivamente em loopback (127.0.0.1) e valida destino loopback fixo
 *    em COREMINER_API_URL (recusa hosts externos, credenciais ou paths não-raiz).
 * 2. Valida o cabeçalho `Host` contra lista explícita de autoridades locais com a
 *    porta efetiva ANTES de qualquer roteamento (estáticos e /coreminer-api).
 * 3. Valida `Origin` em /coreminer-api por correspondência EXATA de esquema, host e
 *    porta (mesma origem que `Host`; sem curingas, sem substring, sem X-Forwarded-*).
 *    - POST exige `Origin` obrigatoriamente (rejeita ausente, null, externo, divergente).
 *    - GET sem `Origin` é restrito exclusivamente às leituras locais permitidas
 *      (`/api/health`, `/api/projects/example`); se `Origin` estiver presente, exige
 *      correspondência exata.
 * 4. Allowlist explícita de pares (método, rota) — bloqueia encaminhamento genérico
 *    e endpoints administrativos (ex.: `/api/user-models/reload`).
 * 5. Limite estrito de corpo (5 MB) verificado em Content-Length e no stream.
 * 6. Repassa o `Origin` validado ao backend; nunca habilita CORS irrestrito nem
 *    registra tokens ou conteúdo de planilhas em logs.
 */

import { existsSync, readFileSync } from 'node:fs';
import { createServer as createHttpServer, request as httpRequest } from 'node:http';
import { createServer as createHttpsServer, request as httpsRequest } from 'node:https';
import { dirname, extname, normalize, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = dirname(fileURLToPath(import.meta.url));
const rootDir = resolve(__dirname, '..');
const distDir = resolve(rootDir, 'dist');

export const MAX_PROXY_BODY_BYTES = 5_000_000;
const LOOPBACK_HOSTS = new Set(['127.0.0.1', 'localhost', '[::1]', '::1']);

/**
 * Pares (rota, métodos) estritamente necessários ao suplemento Excel.
 * Qualquer outra rota retorna 403; método fora da lista em rota permitida retorna 405.
 */
export const ALLOWED_PROXY_ROUTES = new Map([
  ['/api/health', new Set(['GET'])],
  ['/api/projects/example', new Set(['GET'])],
  ['/mcp', new Set(['POST'])],
  ['/api/simulate', new Set(['POST'])],
  ['/api/export/xlsx', new Set(['POST'])],
]);

const MIME_TYPES = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.png': 'image/png',
  '.json': 'application/json; charset=utf-8',
  '.map': 'application/json; charset=utf-8',
};

/** Valida a porta de escuta local (1..65535). */
export function parseLocalPort(rawPort, fallback = 3443) {
  const num = Number(rawPort ?? String(fallback));
  if (!Number.isInteger(num) || num < 1 || num > 65535) {
    throw new Error(`Porta local inválida para dev-server: ${String(rawPort)}`);
  }
  return num;
}

/** Valida que o destino do proxy é estritamente um servidor local em loopback. */
export function validateBackendUrl(rawUrl) {
  let parsed;
  try {
    parsed = new URL(rawUrl);
  } catch {
    throw new Error(`COREMINER_API_URL inválida: ${String(rawUrl)}`);
  }
  if (parsed.protocol !== 'http:' && parsed.protocol !== 'https:') {
    throw new Error(`Protocolo não permitido em COREMINER_API_URL: ${parsed.protocol}`);
  }
  if (!LOOPBACK_HOSTS.has(parsed.hostname.toLowerCase())) {
    throw new Error(
      `COREMINER_API_URL deve apontar exclusivamente para loopback local (recebido: ${parsed.hostname}).`,
    );
  }
  if (parsed.username || parsed.password) {
    throw new Error('COREMINER_API_URL não pode conter credenciais embutidas.');
  }
  if ((parsed.pathname && parsed.pathname !== '/') || parsed.search || parsed.hash) {
    throw new Error('COREMINER_API_URL deve conter apenas esquema, host loopback e porta.');
  }
  const effectivePort = Number(parsed.port || (parsed.protocol === 'https:' ? 443 : 80));
  if (!Number.isInteger(effectivePort) || effectivePort < 1 || effectivePort > 65535) {
    throw new Error(`Porta inválida em COREMINER_API_URL: ${parsed.port}`);
  }
  return parsed;
}

/** Constrói conjunto explícito de autoridades locais válidas para a porta efetiva. */
export function buildAllowedHostAuthorities(port, scheme) {
  const allowed = new Set([
    `127.0.0.1:${port}`,
    `localhost:${port}`,
    `[::1]:${port}`,
  ]);
  const isDefaultPort = (scheme === 'https' && port === 443) || (scheme === 'http' && port === 80);
  if (isDefaultPort) {
    allowed.add('127.0.0.1');
    allowed.add('localhost');
    allowed.add('[::1]');
  }
  return allowed;
}

/** Constrói conjunto explícito de origens exatas (esquema + autoridade local + porta). */
export function buildAllowedOrigins(port, scheme) {
  const origins = new Set();
  for (const authority of buildAllowedHostAuthorities(port, scheme)) {
    origins.add(`${scheme}://${authority}`);
  }
  return origins;
}

function sendJsonError(res, statusCode, message) {
  const headers = {
    'content-type': 'application/json; charset=utf-8',
    'x-content-type-options': 'nosniff',
    'cache-control': 'no-store',
  };
  if (statusCode === 413) {
    headers.connection = 'close';
  }
  res.writeHead(statusCode, headers);
  res.end(JSON.stringify({ message }));
}

/**
 * Valida cabeçalho Origin no ingresso do proxy /coreminer-api/*.
 * Exige correspondência EXATA de esquema, host e porta com a autoridade da requisição.
 */
function validateProxyOrigin(req, method, hostHeader, allowedOrigins, scheme) {
  const rawOrigin = req.headers.origin;
  if (Array.isArray(rawOrigin)) {
    return { ok: false, reason: 'Cabeçalho Origin duplicado.' };
  }
  if (rawOrigin === undefined || rawOrigin === '') {
    if (method === 'GET') {
      return { ok: true, validatedOrigin: null };
    }
    return {
      ok: false,
      reason: 'Cabeçalho Origin obrigatório em operações POST no proxy local.',
    };
  }
  const origin = rawOrigin.trim();
  if (origin.toLowerCase() === 'null' || !allowedOrigins.has(origin.toLowerCase())) {
    return {
      ok: false,
      reason: 'Origem HTTP não autorizada para este proxy de desenvolvimento local.',
    };
  }
  const expectedSameOrigin = `${scheme}://${hostHeader.toLowerCase()}`;
  if (origin.toLowerCase() !== expectedSameOrigin) {
    return {
      ok: false,
      reason: 'Cabeçalho Origin diverge da autoridade Host desta requisição.',
    };
  }
  return { ok: true, validatedOrigin: origin };
}

function proxyToCoreMiner(req, res, backendUrl, targetPath, validatedOrigin) {
  const rawContentLength = req.headers['content-length'];
  if (rawContentLength !== undefined) {
    const parsedLen = Number(rawContentLength);
    if (!Number.isInteger(parsedLen) || parsedLen < 0) {
      sendJsonError(res, 400, 'Cabeçalho Content-Length inválido.');
      return;
    }
    if (parsedLen > MAX_PROXY_BODY_BYTES) {
      sendJsonError(res, 413, 'Corpo da requisição excede o limite de 5 MB.');
      return;
    }
  }

  const chunks = [];
  let receivedBytes = 0;
  let aborted = false;

  req.on('data', (chunk) => {
    if (aborted) {
      return;
    }
    receivedBytes += chunk.length;
    if (receivedBytes > MAX_PROXY_BODY_BYTES) {
      aborted = true;
      sendJsonError(res, 413, 'Corpo da requisição excede o limite de 5 MB.');
      req.destroy();
      return;
    }
    chunks.push(chunk);
  });

  req.on('end', () => {
    if (aborted) {
      return;
    }
    const bodyBuffer = Buffer.concat(chunks);
    const transport = backendUrl.protocol === 'https:' ? httpsRequest : httpRequest;
    const backendPort = Number(backendUrl.port || (backendUrl.protocol === 'https:' ? 443 : 80));
    const backendHostHeader = `${backendUrl.hostname}:${backendPort}`;

    const forwardHeaders = {
      host: backendHostHeader,
      ...(req.headers['content-type'] ? { 'content-type': req.headers['content-type'] } : {}),
      ...(req.headers.authorization ? { authorization: req.headers.authorization } : {}),
      ...(validatedOrigin ? { origin: validatedOrigin } : {}),
      ...(bodyBuffer.length > 0 ? { 'content-length': String(bodyBuffer.length) } : {}),
    };

    const proxyReq = transport(
      {
        hostname: backendUrl.hostname,
        port: backendPort,
        path: targetPath,
        method: req.method,
        headers: forwardHeaders,
      },
      (proxyRes) => {
        res.writeHead(proxyRes.statusCode ?? 502, {
          'content-type': proxyRes.headers['content-type'] ?? 'application/json',
          'x-content-type-options': 'nosniff',
          'cache-control': 'no-store',
        });
        proxyRes.pipe(res);
      },
    );

    proxyReq.on('error', () => {
      sendJsonError(
        res,
        502,
        `Backend CoreMiner indisponível em ${backendUrl.origin}. Verifique se uvicorn está ativo.`,
      );
    });

    if (bodyBuffer.length > 0) {
      proxyReq.write(bodyBuffer);
    }
    proxyReq.end();
  });
}

function createRequestHandler({ port, scheme, backendUrl, staticDir }) {
  const allowedHosts = buildAllowedHostAuthorities(port, scheme);
  const allowedOrigins = buildAllowedOrigins(port, scheme);

  return function handleRequest(req, res) {
    // 1. Validação estrita de Host ANTES de qualquer roteamento (estáticos ou proxy).
    const rawHost = req.headers.host;
    if (typeof rawHost !== 'string' || !allowedHosts.has(rawHost.trim().toLowerCase())) {
      sendJsonError(res, 400, 'Cabeçalho Host ausente ou não autorizado.');
      return;
    }
    const hostHeader = rawHost.trim();
    const method = (req.method ?? 'GET').toUpperCase();

    // Parse estrito do caminho sem confiar em X-Forwarded-* nem permitir path traversal.
    const rawUrl = req.url ?? '/';
    let reqUrl;
    try {
      reqUrl = new URL(rawUrl, `${scheme}://${hostHeader}`);
    } catch {
      sendJsonError(res, 400, 'URL da requisição malformada.');
      return;
    }

    if (rawUrl.includes('..') || rawUrl.toLowerCase().includes('%2e')) {
      sendJsonError(res, 403, 'Sequência de caminho não permitida.');
      return;
    }

    // 2. Rota do proxy /coreminer-api/*
    if (reqUrl.pathname === '/coreminer-api' || reqUrl.pathname.startsWith('/coreminer-api/')) {
      const targetPath = reqUrl.pathname.slice('/coreminer-api'.length) || '/';
      if (reqUrl.search) {
        sendJsonError(res, 403, 'Parâmetros de query não permitidos nas rotas do proxy.');
        return;
      }

      // 2a. Validação de Origin ANTES de qualquer encaminhamento.
      const originCheck = validateProxyOrigin(req, method, hostHeader, allowedOrigins, scheme);
      if (!originCheck.ok) {
        sendJsonError(res, 403, originCheck.reason);
        return;
      }

      // 2b. Allowlist explícita de rota e método HTTP.
      const allowedMethods = ALLOWED_PROXY_ROUTES.get(targetPath);
      if (!allowedMethods) {
        sendJsonError(res, 403, 'Rota não permitida pelo proxy do suplemento Excel.');
        return;
      }
      if (!allowedMethods.has(method)) {
        res.setHeader('Allow', Array.from(allowedMethods).join(', '));
        sendJsonError(res, 405, `Método HTTP ${method} não permitido para esta rota.`);
        return;
      }

      proxyToCoreMiner(req, res, backendUrl, targetPath, originCheck.validatedOrigin);
      return;
    }

    // 3. Arquivos estáticos do painel lateral (somente GET/HEAD).
    if (method !== 'GET' && method !== 'HEAD') {
      res.setHeader('Allow', 'GET, HEAD');
      sendJsonError(res, 405, `Método HTTP ${method} não permitido para arquivos estáticos.`);
      return;
    }

    const safePath = normalize(reqUrl.pathname === '/' ? '/taskpane.html' : reqUrl.pathname).replace(
      /^(\.\.(\/|\\|$))+/,
      '',
    );
    const fullPath = resolve(staticDir, `.${safePath}`);
    if (!fullPath.startsWith(staticDir) || !existsSync(fullPath)) {
      res.writeHead(404, {
        'content-type': 'text/plain; charset=utf-8',
        'x-content-type-options': 'nosniff',
      });
      res.end('Arquivo não encontrado. Execute "npm run build" em integrations/excel/.');
      return;
    }
    const ext = extname(fullPath).toLowerCase();
    res.writeHead(200, {
      'content-type': MIME_TYPES[ext] ?? 'application/octet-stream',
      'x-content-type-options': 'nosniff',
      'cache-control': 'no-store',
    });
    if (method === 'HEAD') {
      res.end();
      return;
    }
    res.end(readFileSync(fullPath));
  };
}

export function startDevServer() {
  const port = parseLocalPort(process.env.COREMINER_EXCEL_PORT, 3443);
  const backendUrl = validateBackendUrl(process.env.COREMINER_API_URL ?? 'http://127.0.0.1:8000');

  const disableTls = process.env.COREMINER_EXCEL_DISABLE_TLS === '1';
  const certFile = resolve(rootDir, process.env.COREMINER_EXCEL_CERT_PATH || '.certs/localhost.pem');
  const keyFile = resolve(rootDir, process.env.COREMINER_EXCEL_KEY_PATH || '.certs/localhost-key.pem');
  const hasTls = !disableTls && existsSync(certFile) && existsSync(keyFile);
  const scheme = hasTls ? 'https' : 'http';

  const handler = createRequestHandler({
    port,
    scheme,
    backendUrl,
    staticDir: distDir,
  });

  const server = hasTls
    ? createHttpsServer({ cert: readFileSync(certFile), key: readFileSync(keyFile) }, handler)
    : createHttpServer(handler);

  server.listen(port, '127.0.0.1', () => {
    if (hasTls) {
      console.log(
        `CoreMiner Excel Add-in HTTPS dev server (loopback) em https://localhost:${port}/taskpane.html (proxy -> ${backendUrl.origin})`,
      );
    } else {
      console.warn(
        `AVISO: certificados .certs/localhost.pem não encontrados. Servidor iniciado em HTTP loopback (http://127.0.0.1:${port}/taskpane.html) apenas para prévia local; Excel Desktop exige HTTPS.`,
      );
    }
  });
  return server;
}

const isEntryPoint =
  process.argv[1] !== undefined && resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isEntryPoint) {
  startDevServer();
}
