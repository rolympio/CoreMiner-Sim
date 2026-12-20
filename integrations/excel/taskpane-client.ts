/**
 * Adaptador mínimo Office.js -> CoreMiner MCP Streamable HTTP (/mcp).
 * Não contém nenhum cálculo matemático: delega 100% ao solver oficial do backend CoreMiner.
 */

export interface CoreMinerClientConfig {
  baseUrl: string; // Ex.: https://coreminer-api.empresa.internal
  getBearerToken: () => Promise<string>; // Entra ID NAA / MSAL.js
}

export async function callCoreMinerMcpTool<T>(
  config: CoreMinerClientConfig,
  toolName: string,
  args: Record<string, unknown>,
): Promise<T> {
  const token = await config.getBearerToken();
  const response = await fetch(`${config.baseUrl.replace(/\/$/, '')}/mcp`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      jsonrpc: '2.0',
      id: Date.now(),
      method: 'tools/call',
      params: { name: toolName, arguments: args },
    }),
  });
  if (!response.ok) {
    throw new Error(`CoreMiner API HTTP ${response.status}`);
  }
  const payload = (await response.json()) as {
    result?: { isError?: boolean; structuredContent?: T; content?: Array<{ text: string }> };
    error?: { message: string };
  };
  if (payload.error) {
    throw new Error(payload.error.message);
  }
  if (payload.result?.isError) {
    throw new Error(payload.result.content?.[0]?.text ?? 'Erro na ferramenta CoreMiner');
  }
  return payload.result?.structuredContent as T;
}
