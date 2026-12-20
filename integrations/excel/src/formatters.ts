/**
 * Formatação brasileira (pt-BR), serialização segura de matrizes Excel e
 * proteção OWASP contra Excel/CSV Formula Injection.
 *
 * IMPORTANTE: Este módulo NÃO contém nenhuma equação científica ou cálculo
 * metalúrgico. Toda computação física é delegada ao backend oficial CoreMiner-Sim.
 */

const PT_BR_FIXED_2 = new Intl.NumberFormat('pt-BR', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const PT_BR_FIXED_4 = new Intl.NumberFormat('pt-BR', {
  minimumFractionDigits: 2,
  maximumFractionDigits: 4,
});

const FORMULA_DANGEROUS_PREFIXES = ['=', '+', '-', '@', '\t', '\r', '\n'];

/** Formata número com separador decimal brasileiro (vírgula). */
export function formatNumberPtBr(value: number | null | undefined, digits: 2 | 4 = 2): string {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return '—';
  }
  return digits === 4 ? PT_BR_FIXED_4.format(value) : PT_BR_FIXED_2.format(value);
}

/** Formata resíduos pequenos em notação científica pt-BR (ex.: 2,21e-9). */
export function formatResidualPtBr(value: number | null | undefined): string {
  if (value === null || value === undefined || !Number.isFinite(value)) {
    return '—';
  }
  if (value === 0) {
    return '0,00';
  }
  if (Math.abs(value) < 1e-3) {
    return value.toExponential(3).replace('.', ',');
  }
  return PT_BR_FIXED_4.format(value);
}

/**
 * Proteção OWASP contra Excel Formula Injection ao gravar textos em células.
 * Qualquer string iniciada por =, +, -, @, TAB, CR ou LF (mesmo após espaços)
 * recebe apóstrofo inicial para forçar interpretação literal no Excel.
 */
export function sanitizeCellForExcel(value: string | number | boolean | null | undefined): string | number {
  if (value === null || value === undefined) {
    return '';
  }
  if (typeof value === 'number') {
    return Number.isFinite(value) ? value : '';
  }
  if (typeof value === 'boolean') {
    return value ? 'Sim' : 'Não';
  }
  const trimmed = value.trimStart();
  const isDangerous =
    FORMULA_DANGEROUS_PREFIXES.some((prefix) => value.startsWith(prefix)) ||
    ['=', '+', '-', '@'].some((prefix) => trimmed.startsWith(prefix));
  return isDangerous ? `'${value}` : value;
}

/** Escapa campo para CSV UTF-8 separado por ponto e vírgula. */
export function escapeCsvField(raw: unknown): string {
  if (raw === null || raw === undefined) {
    return '';
  }
  const text = typeof raw === 'number' ? String(raw) : String(raw);
  if (text.includes(';') || text.includes('"') || text.includes('\n') || text.includes('\r')) {
    return `"${text.replace(/"/g, '""')}"`;
  }
  return text;
}

/** Converte matriz 2D lida do Excel em CSV UTF-8 codificado em Base64. */
export function matrixToCsvBase64(values: unknown[][]): string {
  const csvText = values
    .map((row) => row.map((cell) => escapeCsvField(cell)).join(';'))
    .join('\n');
  const utf8Bytes = new TextEncoder().encode(csvText);
  if (typeof Buffer !== 'undefined') {
    return Buffer.from(utf8Bytes).toString('base64');
  }
  let binary = '';
  for (const byte of utf8Bytes) {
    binary += String.fromCharCode(byte);
  }
  return btoa(binary);
}

/** Gera nome válido e único para nova aba do Excel (máximo 31 caracteres, sem sobrescrever). */
export function buildSafeResultSheetName(existingNames: string[], now: Date = new Date()): string {
  const hh = String(now.getHours()).padStart(2, '0');
  const mm = String(now.getMinutes()).padStart(2, '0');
  const ss = String(now.getSeconds()).padStart(2, '0');
  const base = `CoreMiner_${hh}${mm}${ss}`;
  const lowerExisting = new Set(existingNames.map((n) => n.toLowerCase()));
  if (!lowerExisting.has(base.toLowerCase())) {
    return base;
  }
  for (let i = 2; i <= 99; i += 1) {
    const candidate = `${base}_${i}`.slice(0, 31);
    if (!lowerExisting.has(candidate.toLowerCase())) {
      return candidate;
    }
  }
  return `CoreMiner_${Date.now()}`.slice(0, 31);
}
