/**
 * Cliente TypeScript oficial do suplemento Excel CoreMiner-Sim.
 * Comunica-se exclusivamente com o backend CoreMiner-Sim (/api/* e /mcp Streamable HTTP).
 *
 * REGRA INEGOCIÁVEL: Não contém nenhum cálculo matemático ou equação científica.
 * Todo cálculo de P80, balanço de massa, hidrociclone, moagem, calibração ou otimização
 * é delegado integralmente ao núcleo Python oficial do CoreMiner-Sim.
 */

import type {
  HealthCheckResult,
  ProjectSpec,
  SimulationResult,
} from './src/types.ts';

export interface CoreMinerClientConfig {
  /** URL base da API CoreMiner (ex.: https://localhost:3443/coreminer-api ou http://127.0.0.1:8000). */
  baseUrl: string;
  /** Provedor opcional de token Bearer (Entra ID NAA / MSAL.js). Em modo local pode retornar ''. */
  getBearerToken: () => Promise<string>;
  /** Implementação opcional de fetch (para injeção em testes automatizados). */
  fetchImpl?: typeof fetch;
  /**
   * Origem explícita opcional para clientes Node/não-navegador ao falar com o proxy local
   * (em navegadores/WebView2 o host envia Origin automaticamente em POST).
   */
  origin?: string;
}

export class CoreMinerApiError extends Error {
  readonly statusCode: number | null;
  readonly rpcCode: number | null;
  readonly details: string;

  constructor(
    message: string,
    options: { statusCode?: number | null; rpcCode?: number | null; details?: string } = {},
  ) {
    super(message);
    this.name = 'CoreMinerApiError';
    this.statusCode = options.statusCode ?? null;
    this.rpcCode = options.rpcCode ?? null;
    this.details = options.details ?? '';
  }
}

interface JsonRpcResponse<T> {
  jsonrpc?: string;
  id?: number | string | null;
  result?: T;
  error?: { code?: number; message?: string };
}

interface McpToolCallEnvelope<T> {
  isError?: boolean;
  structuredContent?: T;
  content?: Array<{ type?: string; text?: string }>;
}

function normalizeBaseUrl(baseUrl: string): string {
  const trimmed = baseUrl.trim().replace(/\/+$/, '');
  if (!trimmed) {
    throw new CoreMinerApiError('Informe o endereço da API CoreMiner antes de executar.');
  }
  return trimmed;
}

async function buildHeaders(
  config: CoreMinerClientConfig,
  contentType?: string,
): Promise<Record<string, string>> {
  const headers: Record<string, string> = {};
  if (contentType) {
    headers['Content-Type'] = contentType;
  }
  const explicitOrigin = config.origin?.trim();
  if (explicitOrigin) {
    headers.Origin = explicitOrigin;
  }
  const token = (await config.getBearerToken()).trim();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  return headers;
}

async function safeFetch(
  config: CoreMinerClientConfig,
  url: string,
  init: RequestInit,
): Promise<Response> {
  const fn = config.fetchImpl ?? fetch;
  try {
    return await fn(url, init);
  } catch (err) {
    const rawMsg = err instanceof Error ? err.message : String(err);
    throw new CoreMinerApiError(
      `Falha de rede ao conectar em ${url}. Verifique se o backend CoreMiner-Sim está ativo, se o certificado HTTPS local é confiável e se o proxy/CORS está configurado.`,
      { details: rawMsg },
    );
  }
}

async function callMcpRpc<T>(
  config: CoreMinerClientConfig,
  method: string,
  params: Record<string, unknown>,
): Promise<T> {
  const url = `${normalizeBaseUrl(config.baseUrl)}/mcp`;
  const headers = await buildHeaders(config, 'application/json');
  const response = await safeFetch(config, url, {
    method: 'POST',
    headers,
    body: JSON.stringify({
      jsonrpc: '2.0',
      id: Date.now(),
      method,
      params,
    }),
  });
  if (!response.ok) {
    let bodyText = '';
    try {
      bodyText = await response.text();
    } catch {
      bodyText = '';
    }
    throw new CoreMinerApiError(`CoreMiner API HTTP ${response.status}`, {
      statusCode: response.status,
      details: bodyText,
    });
  }
  const payload = (await response.json()) as JsonRpcResponse<T>;
  if (payload.error) {
    throw new CoreMinerApiError(payload.error.message ?? 'Erro JSON-RPC no servidor MCP CoreMiner', {
      statusCode: response.status,
      rpcCode: payload.error.code ?? null,
    });
  }
  return payload.result as T;
}

/**
 * Invoca uma ferramenta MCP oficial em POST /mcp (assinatura preservada para compatibilidade).
 */
export async function callCoreMinerMcpTool<T>(
  config: CoreMinerClientConfig,
  toolName: string,
  args: Record<string, unknown>,
): Promise<T> {
  const result = await callMcpRpc<McpToolCallEnvelope<T>>(config, 'tools/call', {
    name: toolName,
    arguments: args,
  });
  if (result?.isError) {
    const rawText = result.content?.[0]?.text ?? 'Erro na ferramenta CoreMiner';
    let parsedMessage = rawText;
    try {
      const parsed = JSON.parse(rawText) as { message?: string; error_type?: string };
      if (parsed.message) {
        parsedMessage = parsed.error_type
          ? `[${parsed.error_type}] ${parsed.message}`
          : parsed.message;
      }
    } catch {
      parsedMessage = rawText;
    }
    throw new CoreMinerApiError(parsedMessage, { details: rawText });
  }
  return result?.structuredContent as T;
}

/** Inicializa sessão MCP 2025-03-26 e retorna capacidades do servidor. */
export async function initializeMcp(config: CoreMinerClientConfig): Promise<{
  protocolVersion: string;
  serverInfo: { name: string; version: string };
}> {
  return callMcpRpc(config, 'initialize', {});
}

/** Lista as ferramentas MCP registradas no servidor CoreMiner-Sim. */
export async function listMcpTools(
  config: CoreMinerClientConfig,
): Promise<{ tools: Array<{ name: string; description: string }> }> {
  return callMcpRpc(config, 'tools/list', {});
}

/** Testa conectividade REST (/api/health) e MCP (/mcp initialize + tools/list). */
export async function checkCoreMinerHealth(
  config: CoreMinerClientConfig,
): Promise<HealthCheckResult> {
  const base = normalizeBaseUrl(config.baseUrl);
  const headers = await buildHeaders(config);
  const healthResp = await safeFetch(config, `${base}/api/health`, { method: 'GET', headers });
  if (!healthResp.ok) {
    throw new CoreMinerApiError(`CoreMiner /api/health retornou HTTP ${healthResp.status}`, {
      statusCode: healthResp.status,
    });
  }
  const health = (await healthResp.json()) as { status: string; version: string };
  const init = await initializeMcp(config);
  const listed = await listMcpTools(config);
  return {
    status: health.status,
    version: health.version,
    mcpProtocolVersion: init.protocolVersion,
    mcpServerName: init.serverInfo.name,
    mcpToolsCount: listed.tools.length,
  };
}

/** Obtém o projeto demonstrativo oficial diretamente da API REST. */
export async function getExampleProject(config: CoreMinerClientConfig): Promise<ProjectSpec> {
  const base = normalizeBaseUrl(config.baseUrl);
  const headers = await buildHeaders(config);
  const resp = await safeFetch(config, `${base}/api/projects/example`, { method: 'GET', headers });
  if (!resp.ok) {
    throw new CoreMinerApiError(`Erro ao obter projeto exemplo: HTTP ${resp.status}`, {
      statusCode: resp.status,
    });
  }
  return (await resp.json()) as ProjectSpec;
}

/** Executa simulação direta via POST /api/simulate (para conferência de paridade com MCP). */
export async function runDirectSimulation(
  config: CoreMinerClientConfig,
  project: ProjectSpec,
): Promise<SimulationResult> {
  const base = normalizeBaseUrl(config.baseUrl);
  const headers = await buildHeaders(config, 'application/json');
  const resp = await safeFetch(config, `${base}/api/simulate`, {
    method: 'POST',
    headers,
    body: JSON.stringify(project),
  });
  if (!resp.ok) {
    const text = await resp.text().catch(() => '');
    throw new CoreMinerApiError(`Erro na simulação REST: HTTP ${resp.status}`, {
      statusCode: resp.status,
      details: text,
    });
  }
  return (await resp.json()) as SimulationResult;
}

/** Solicita exportação oficial .xlsx gerada pelo backend (POST /api/export/xlsx). */
export async function exportProjectXlsx(
  config: CoreMinerClientConfig,
  project: ProjectSpec,
): Promise<ArrayBuffer> {
  const base = normalizeBaseUrl(config.baseUrl);
  const headers = await buildHeaders(config, 'application/json');
  const resp = await safeFetch(config, `${base}/api/export/xlsx`, {
    method: 'POST',
    headers,
    body: JSON.stringify(project),
  });
  if (!resp.ok) {
    const text = await resp.text().catch(() => '');
    throw new CoreMinerApiError(`Erro ao exportar .xlsx: HTTP ${resp.status}`, {
      statusCode: resp.status,
      details: text,
    });
  }
  return resp.arrayBuffer();
}
