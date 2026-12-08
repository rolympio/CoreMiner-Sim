import { useState } from 'react';

function Cell({
  value,
  label,
  onChange,
}: {
  value: number;
  label: string;
  onChange: (value: number) => void;
}) {
  const [draft, setDraft] = useState<string | null>(null);
  const parse = (text: string) => {
    const number = Number(text.trim().replace(',', '.'));
    return text.trim() !== '' && Number.isFinite(number) ? number : null;
  };
  return (
    <input
      aria-label={label}
      aria-invalid={draft !== null && parse(draft) === null}
      inputMode="decimal"
      value={draft ?? String(value)}
      onChange={(event) => {
        setDraft(event.target.value);
        const parsed = parse(event.target.value);
        if (parsed !== null) onChange(parsed);
      }}
      onBlur={() => {
        if (draft !== null && parse(draft) !== null) setDraft(null);
      }}
    />
  );
}

/** Tabela editável com linhas e colunas identificadas. */
export function Grid({
  label,
  unit,
  help,
  rows,
  columns,
  values,
  onChange,
}: {
  label: string;
  unit: string;
  help: string;
  rows: string[];
  columns: string[];
  values: number[][];
  onChange: (values: number[][]) => void;
}) {
  // Completa com zeros quando a malha ou as espécies mudaram.
  const full = rows.map((_, r) => columns.map((__, c) => values[r]?.[c] ?? 0));
  return (
    <div className="field">
      <span className="field-label">
        {label} <em>{unit}</em>
      </span>
      <small>{help}</small>
      <div className="grid-scroll">
        <table className="grid-table">
          <thead>
            <tr>
              <td />
              {columns.map((c) => (
                <th key={c} scope="col">
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, r) => (
              <tr key={row}>
                <th scope="row">{row}</th>
                {columns.map((column, c) => (
                  <td key={column}>
                    <Cell
                      label={`${label}: ${row}, ${column}`}
                      value={full[r]?.[c] ?? 0}
                      onChange={(v) => {
                        onChange(
                          full.map((line, i) =>
                            line.map((old, j) => (i === r && j === c ? v : old)),
                          ),
                        );
                      }}
                    />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
