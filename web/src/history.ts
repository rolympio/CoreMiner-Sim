export type History = { past: string[]; present: string; future: string[] };

export const start = (present: string): History => ({ past: [], present, future: [] });

export function record(h: History, next: string): History {
  if (next === h.present) return h;
  return { past: [...h.past.slice(-99), h.present], present: next, future: [] };
}

export function undo(h: History): History {
  const previous = h.past.at(-1);
  if (previous === undefined) return h;
  return { past: h.past.slice(0, -1), present: previous, future: [h.present, ...h.future] };
}

export function redo(h: History): History {
  const [next, ...future] = h.future;
  if (next === undefined) return h;
  return { past: [...h.past, h.present], present: next, future };
}
