import { useState } from 'react';
import { TextField } from './Fields';
import { GLYPH_NAMES } from './icons';
import {
  type Feed,
  formatMatrix,
  formatNumbers,
  parseMatrix,
  parseNumbers,
  portsOf,
  type Settings,
  type UnitData,
  type UnitNode,
} from './model';

type ParamSchema = {
  type?: string;
  items?: { type?: string };
  description?: string;
  unit?: string;
  default?: number;
};

const one = (text: string) => {
  const values = parseNumbers(text);
  return values?.length === 1 ? (values[0] ?? null) : null;
};

const parsePassing = (text: string, count: number) => {
  const values = parseNumbers(text);
  return values?.length === count && values.every((v) => v >= 0 && v <= 100) ? values : null;
};

/** "nome densidade" ou "nome densidade Fe% SiO2%". */
const parseSpecies = (text: string): Settings['species'] | null => {
  const lines = text.split('\n').filter((line) => line.trim());
  const species = lines.map((line) => {
    const parts = line.trim().split(/\s+/);
    const numbers: number[] = [];
    while (parts.length > 1 && numbers.length < 3) {
      const value = Number(parts.at(-1)?.replace(',', '.'));
      if (!Number.isFinite(value)) break;
      numbers.unshift(value);
      parts.pop();
    }
    const [density, fe, sio2] = numbers;
    if (density === undefined || !(density > 0) || numbers.length === 2) return null;
    const base = { id: parts.join(' '), density_t_m3: density };
    return fe === undefined || sio2 === undefined
      ? base
      : { ...base, fe_percent: fe, sio2_percent: sio2 };
  });
  return species.length > 0 && species.every((s) => s !== null) ? species : null;
};

const formatSpecies = (list: Settings['species']) =>
  list
    .map((s) =>
      [s.id, s.density_t_m3, s.fe_percent, s.sio2_percent]
        .filter((v) => v !== null && v !== undefined)
        .join(' '),
    )
    .join('\n');

export function ProjectSettings({
  settings,
  onChange,
}: {
  settings: Settings;
  onChange: (settings: Settings) => void;
}) {
  return (
    <>
      <h2>Projeto</h2>
      <TextField
        label="Nome"
        value={settings.name}
        format={(v) => v}
        parse={(v) => v}
        onChange={(name) => {
          onChange({ ...settings, name });
        }}
      />
      <TextField
        label="Aberturas das peneiras (µm)"
        hint="Decrescentes. O fundo é uma classe a mais."
        value={settings.apertures_um}
        format={formatNumbers}
        parse={parseNumbers}
        onChange={(apertures_um) => {
          onChange({ ...settings, apertures_um });
        }}
      />
      <TextField
        label="Espécies: nome, densidade (t/m³), Fe% e SiO₂%"
        hint="Uma por linha. Os teores são opcionais."
        rows={3}
        value={settings.species}
        format={formatSpecies}
        parse={parseSpecies}
        onChange={(species) => {
          onChange({ ...settings, species });
        }}
      />
      <p>Selecione um equipamento no fluxograma para editar seus parâmetros.</p>
    </>
  );
}

function ParamField({
  name,
  schema,
  value,
  onChange,
}: {
  name: string;
  schema: ParamSchema;
  value: unknown;
  onChange: (value: unknown) => void;
}) {
  const label = `${schema.description ?? name} (${schema.unit ?? '-'})`;
  if (schema.type === 'array' && schema.items?.type === 'string') {
    return (
      <TextField
        label={label}
        rows={3}
        value={(value ?? []) as string[]}
        format={(list) => list.join('\n')}
        parse={(text) => {
          const lines = text.split('\n').map((l) => l.trim());
          const names = lines.filter(Boolean);
          return names.length > 0 && new Set(names).size === names.length ? names : null;
        }}
        onChange={onChange}
      />
    );
  }
  if (schema.type === 'array' && schema.items?.type === 'array') {
    return (
      <TextField
        label={label}
        hint="Uma linha por classe de destino."
        rows={6}
        value={(value ?? []) as number[][]}
        format={formatMatrix}
        parse={parseMatrix}
        onChange={onChange}
      />
    );
  }
  if (schema.type === 'array') {
    return (
      <TextField
        label={label}
        value={(value ?? []) as number[]}
        format={formatNumbers}
        parse={parseNumbers}
        onChange={onChange}
      />
    );
  }
  return (
    <TextField
      label={label}
      value={(value ?? schema.default ?? 0) as number}
      format={(v) => String(v)}
      parse={one}
      onChange={onChange}
    />
  );
}

export function UnitInspector({
  node,
  connectedPorts,
  classes,
  species,
  onChange,
  onImport,
  onCalibrate,
  onRename,
  onDuplicate,
  onDelete,
  onReset,
  onSaveTemplate,
}: {
  node: UnitNode;
  connectedPorts: Set<string>;
  classes: number;
  species: number;
  onImport: (port: string, file: File) => void;
  onCalibrate: (waterToUnderflow: number) => void;
  onRename: (id: string) => boolean;
  onDuplicate: () => void;
  onDelete: () => void;
  onReset: () => void;
  onSaveTemplate: (name: string) => void;
  onChange: (data: UnitData) => void;
}) {
  const { data } = node;
  const ports = portsOf(data);
  const look = data.appearance ?? { icon: '', color: '', flipped: false };
  const [template, setTemplate] = useState('');
  const [water, setWater] = useState(0.3);
  const [tag, setTag] = useState(node.id);
  const [taken, setTaken] = useState(false);
  const properties = (data.spec?.params_schema['properties'] ?? {}) as Record<string, ParamSchema>;
  const setFeed = (port: string, feed: Feed | null) => {
    const others = Object.entries(data.feeds).filter(([key]) => key !== port);
    onChange({ ...data, feeds: Object.fromEntries(feed ? [...others, [port, feed]] : others) });
  };
  const emptyFeed = (): Feed => ({
    solids_tph: Array.from({ length: classes }, () => Array<number>(species).fill(0)),
    water_tph: 0,
  });

  return (
    <>
      <h2>{node.id}</h2>
      <p>{data.spec?.name}</p>
      <form
        className="field"
        onSubmit={(event) => {
          event.preventDefault();
          setTaken(!onRename(tag.trim()));
        }}
      >
        <label>
          Nome (tag)
          <input
            value={tag}
            onChange={(event) => {
              setTag(event.target.value);
              setTaken(false);
            }}
          />
        </label>
        <button type="submit">Renomear</button>
        <small role="status">{taken ? 'Nome vazio ou já usado.' : ''}</small>
      </form>
      <p className="actions">
        <button type="button" onClick={onDuplicate}>
          Duplicar
        </button>
        <button type="button" onClick={onDelete}>
          Excluir
        </button>
        <button type="button" onClick={onReset}>
          Restaurar valores iniciais
        </button>
      </p>
      <fieldset>
        <legend>Desenho</legend>
        <label>
          Ícone
          <select
            value={look.icon}
            onChange={(event) => {
              onChange({ ...data, appearance: { ...look, icon: event.target.value } });
            }}
          >
            <option value="">Padrão do tipo</option>
            {GLYPH_NAMES.map(([value, text]) => (
              <option key={value} value={value}>
                {text}
              </option>
            ))}
          </select>
        </label>
        <label>
          Cor
          <input
            type="color"
            value={look.color || '#4c9be0'}
            onChange={(event) => {
              onChange({ ...data, appearance: { ...look, color: event.target.value } });
            }}
          />
        </label>
        <label>
          <input
            type="checkbox"
            checked={look.flipped}
            onChange={(event) => {
              onChange({ ...data, appearance: { ...look, flipped: event.target.checked } });
            }}
          />
          Inverter (entradas à direita)
        </label>
      </fieldset>
      <form
        className="field"
        onSubmit={(event) => {
          event.preventDefault();
          if (template.trim()) onSaveTemplate(template.trim());
          setTemplate('');
        }}
      >
        <label>
          Guardar como meu equipamento
          <input
            value={template}
            placeholder="Nome na paleta"
            onChange={(event) => {
              setTemplate(event.target.value);
            }}
          />
        </label>
        <button type="submit">Guardar</button>
      </form>
      {Object.entries(properties).map(([name, schema]) => (
        <ParamField
          key={name}
          name={name}
          schema={schema}
          value={data.params[name]}
          onChange={(value) => {
            onChange({ ...data, params: { ...data.params, [name]: value } });
          }}
        />
      ))}
      {ports.inputs
        .filter((port) => !connectedPorts.has(port))
        .map((port) => {
          const feed = data.feeds[port];
          if (!feed) {
            return (
              <button
                key={port}
                type="button"
                onClick={() => {
                  setFeed(port, emptyFeed());
                }}
              >
                Adicionar alimentação na porta {port}
              </button>
            );
          }
          return (
            <fieldset key={port}>
              <legend>Alimentação na porta {port}</legend>
              <TextField
                label="Sólidos (t/h)"
                hint="Linhas: classes, da grossa ao fundo. Colunas: espécies."
                rows={6}
                value={feed.solids_tph}
                format={formatMatrix}
                parse={parseMatrix}
                onChange={(solids_tph) => {
                  setFeed(port, { ...feed, solids_tph });
                }}
              />
              <label>
                Importar CSV ou Excel
                <input
                  type="file"
                  accept=".csv,.txt,.xlsx"
                  onChange={(event) => {
                    const file = event.target.files?.[0];
                    if (file) onImport(port, file);
                    event.target.value = '';
                  }}
                />
              </label>
              <TextField
                label="Água (t/h)"
                value={feed.water_tph}
                format={(v) => String(v)}
                parse={one}
                onChange={(water_tph) => {
                  setFeed(port, { ...feed, water_tph });
                }}
              />
              <button
                type="button"
                onClick={() => {
                  setFeed(port, null);
                }}
              >
                Remover alimentação
              </button>
            </fieldset>
          );
        })}
      {ports.outputs.map((port) => (
        <TextField
          key={port}
          label={`Medido na saída ${port}: passante (%)`}
          hint={`${String(classes - 1)} valores, um por abertura. Vazio remove.`}
          value={data.measured?.[port] ?? []}
          format={formatNumbers}
          parse={(text) => (text.trim() === '' ? [] : parsePassing(text, classes - 1))}
          onChange={(values) => {
            const others = Object.entries(data.measured ?? {}).filter(([key]) => key !== port);
            const next = values.length > 0 ? [...others, [port, values] as const] : others;
            onChange({ ...data, measured: Object.fromEntries(next) });
          }}
        />
      ))}
      {data.type === 'grinding.plitt_cyclone' && (
        <fieldset>
          <legend>Calibrar F1–F3</legend>
          <p>Informe antes a passante medida na saída underflow.</p>
          <TextField
            label="Fração da água ao underflow (medida)"
            value={water}
            format={(v) => String(v)}
            parse={one}
            onChange={setWater}
          />
          <button
            type="button"
            onClick={() => {
              onCalibrate(water);
            }}
          >
            Calibrar
          </button>
        </fieldset>
      )}
    </>
  );
}
