import { useId, useState } from 'react';

type Props<T> = {
  label: string;
  hint?: string;
  unit?: string;
  value: T;
  format: (value: T) => string;
  parse: (text: string) => T | null;
  onChange: (value: T) => void;
  rows?: number;
};

/** Edita como texto e só propaga quando o conteúdo é válido. */
export function TextField<T>({
  label,
  hint,
  unit,
  value,
  format,
  parse,
  onChange,
  rows,
}: Props<T>) {
  const id = useId();
  const [draft, setDraft] = useState<string | null>(null);
  const invalid = draft !== null && parse(draft) === null;
  const props = {
    id,
    value: draft ?? format(value),
    'aria-invalid': invalid,
    'aria-describedby': `${id}-hint`,
    onChange: (event: { target: { value: string } }) => {
      setDraft(event.target.value);
      const parsed = parse(event.target.value);
      if (parsed !== null) onChange(parsed);
    },
    onBlur: () => {
      if (!invalid) setDraft(null);
    },
  };
  return (
    <div className="field">
      <span className="field-label">
        <label htmlFor={id}>{label}</label> {unit && <em>{unit}</em>}
      </span>
      {rows ? <textarea rows={rows} {...props} /> : <input {...props} />}
      <small id={`${id}-hint`}>{invalid ? 'Valor inválido: não aplicado.' : hint}</small>
    </div>
  );
}
