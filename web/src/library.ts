import type { Appearance } from './model';

/** Equipamentos próprios: um tipo existente com nome, parâmetros e aparência salvos. */
export type Template = {
  name: string;
  type: string;
  params: Record<string, unknown>;
  appearance?: Appearance | undefined;
};

const KEY = 'coreminer.meus-equipamentos';

export function loadTemplates(): Template[] {
  try {
    const stored: unknown = JSON.parse(localStorage.getItem(KEY) ?? '[]');
    return Array.isArray(stored)
      ? (stored as Template[]).filter(
          (t) => typeof t.name === 'string' && typeof t.type === 'string',
        )
      : [];
  } catch {
    return [];
  }
}

export function saveTemplates(templates: Template[]): void {
  localStorage.setItem(KEY, JSON.stringify(templates));
}
