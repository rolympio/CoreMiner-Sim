import createClient from 'openapi-fetch';
import type { paths } from './schema';

// fetch resolvido a cada chamada, para os testes poderem substituí-lo.
export const api = createClient<paths>({
  baseUrl: globalThis.location.origin,
  fetch: (request) => globalThis.fetch(request),
});
