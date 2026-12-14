import { useState } from 'react';
import type { components } from './api/schema';

type Project = components['schemas']['Project'];
export type SheetView = components['schemas']['SheetView'];
export type Mapping = components['schemas']['Mapping'];

type Saved = Pick<Mapping, 'first_row' | 'columns' | 'kind' | 'fine_first'>;
const STORE = 'coreminer.mapeamentos';

function loadSaved(): Record<string, Saved> {
  try {
    return JSON.parse(localStorage.getItem(STORE) ?? '{}') as Record<string, Saved>;
  } catch {
    return {};
  }
}

const letter = (col: number) => String.fromCharCode(64 + col);

/** Assistente "Minha planilha": o usuário diz qual coluna é qual espécie; a sugestão vem do cabeçalho. */
export function MappingDialog({
  project,
  view,
  onSheet,
  onPreview,
  onCancel,
  error = '',
}: {
  error?: string;
  project: Project;
  view: SheetView;
  onSheet: (sheet: string) => void;
  onPreview: (mapping: Mapping) => void;
  onCancel: () => void;
}) {
  const species = project.species.map((s) => s.id);
  const targets = project.feeds.map((f) => f.target);
  const [firstRow, setFirstRow] = useState(view.header_row + 1);
  const [target, setTarget] = useState(0);
  const [columns, setColumns] = useState<Record<string, number | null>>(view.columns);
  const [kind, setKind] = useState<'tph' | 'percent'>('tph');
  const [total, setTotal] = useState(0);
  const [water, setWater] = useState(0);
  const [fineFirst, setFineFirst] = useState(false);
  const [saved, setSaved] = useState(loadSaved);
  const [name, setName] = useState('');

  const chosen = (): Record<string, number> =>
    Object.fromEntries(Object.entries(columns).filter((e): e is [string, number] => e[1] !== null));

  const save = () => {
    if (!name.trim()) return;
    const next = {
      ...saved,
      [name.trim()]: { first_row: firstRow, columns: chosen(), kind, fine_first: fineFirst },
    };
    try {
      localStorage.setItem(STORE, JSON.stringify(next));
    } catch {
      /* sem armazenamento: o mapeamento só vale nesta sessão */
    }
    setSaved(next);
  };

  const apply = (key: string) => {
    const m = saved[key];
    if (!m) return;
    setName(key);
    setFirstRow(m.first_row);
    setKind(m.kind);
    setFineFirst(m.fine_first);
    setColumns(Object.fromEntries(species.map((s) => [s, m.columns[s] ?? null])));
  };

  const ready = Object.keys(chosen()).length > 0 && targets.length > 0;
  const cols = Math.max(1, ...view.rows.map((r) => r.length));
  return (
    <div className="modal-backdrop">
      <div role="dialog" aria-modal="true" aria-labelledby="map-title" className="modal">
        <h2 id="map-title">Minha planilha: indique as colunas</h2>
        <p>
          O programa sugeriu as colunas pelo nome do cabeçalho. Confira e corrija. Nada é alterado
          até a próxima tela de conferência.
        </p>
        {view.sheets.length > 1 && (
          <label>
            Aba{' '}
            <select
              value={view.sheet}
              onChange={(e) => {
                onSheet(e.target.value);
              }}
            >
              {view.sheets.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
        )}
        <div className="table-scroll">
          <table aria-label="Primeiras linhas da planilha">
            <thead>
              <tr>
                <th />
                {Array.from({ length: cols }, (_, i) => (
                  <th key={i}>{letter(i + 1)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {view.rows.map((row, r) => (
                <tr key={r}>
                  <th>{r + 1}</th>
                  {Array.from({ length: cols }, (_, c) => (
                    <td key={c}>{row[c] ?? ''}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <label>
          Primeira linha de dados{' '}
          <input
            type="number"
            min={1}
            value={firstRow}
            onChange={(e) => {
              setFirstRow(Math.max(1, Number(e.target.value)));
            }}
          />
        </label>
        <label>
          Alimentação de destino{' '}
          <select
            value={target}
            onChange={(e) => {
              setTarget(Number(e.target.value));
            }}
          >
            {targets.map((t, i) => (
              <option key={`${t.unit}.${t.port}`} value={i}>
                {t.unit}.{t.port}
              </option>
            ))}
          </select>
        </label>
        {species.map((s) => (
          <label key={s}>
            Coluna de {s}{' '}
            <select
              value={columns[s] ?? ''}
              onChange={(e) => {
                setColumns({ ...columns, [s]: e.target.value ? Number(e.target.value) : null });
              }}
            >
              <option value="">(não está na planilha)</option>
              {Array.from({ length: cols }, (_, i) => (
                <option key={i} value={i + 1}>
                  {letter(i + 1)}
                </option>
              ))}
            </select>
          </label>
        ))}
        <label>
          Os valores estão em{' '}
          <select
            value={kind}
            onChange={(e) => {
              setKind(e.target.value as 'tph' | 'percent');
            }}
          >
            <option value="tph">t/h por classe</option>
            <option value="percent">% do total</option>
          </select>
        </label>
        {kind === 'percent' && (
          <label>
            Vazão total de sólidos (t/h){' '}
            <input
              type="number"
              min={0}
              value={total}
              onChange={(e) => {
                setTotal(Number(e.target.value));
              }}
            />
          </label>
        )}
        <label>
          Água (t/h){' '}
          <input
            type="number"
            min={0}
            value={water}
            onChange={(e) => {
              setWater(Number(e.target.value));
            }}
          />
        </label>
        <label>
          <input
            type="checkbox"
            checked={fineFirst}
            onChange={(e) => {
              setFineFirst(e.target.checked);
            }}
          />{' '}
          As classes começam pela mais fina
        </label>
        <fieldset>
          <legend>Mapeamentos salvos neste computador</legend>
          {Object.keys(saved).length > 0 && (
            <select
              aria-label="Mapeamento salvo"
              value=""
              onChange={(e) => {
                apply(e.target.value);
              }}
            >
              <option value="">Usar um mapeamento salvo…</option>
              {Object.keys(saved).map((k) => (
                <option key={k}>{k}</option>
              ))}
            </select>
          )}
          <input
            aria-label="Nome do mapeamento"
            placeholder="Ex.: Laboratório X"
            value={name}
            onChange={(e) => {
              setName(e.target.value);
            }}
          />
          <button type="button" disabled={!name.trim()} onClick={save}>
            Salvar mapeamento
          </button>
        </fieldset>
        {error && (
          <p role="alert" className="error">
            {error}
          </p>
        )}
        <div className="modal-actions">
          <button type="button" onClick={onCancel}>
            Cancelar
          </button>
          <button
            type="button"
            disabled={!ready}
            onClick={() => {
              const destination = targets[target];
              if (!destination) return;
              onPreview({
                sheet: view.sheet,
                first_row: firstRow,
                target: destination,
                columns: chosen(),
                kind,
                total_tph: total,
                water_tph: water,
                fine_first: fineFirst,
              });
            }}
          >
            Conferir
          </button>
        </div>
      </div>
    </div>
  );
}
