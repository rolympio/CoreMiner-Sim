import { useState } from 'react';
import { TextField } from './Fields';
import {
  type Feed,
  formatMatrix,
  formatNumbers,
  parseMatrix,
  parseNumbers,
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

const parseSpecies = (text: string): Settings['species'] | null => {
  const lines = text.split('\n').filter((line) => line.trim());
  const species = lines.map((line) => {
    const parts = line.trim().split(/\s+/);
    const density = Number(parts.pop()?.replace(',', '.'));
    const id = parts.join(' ');
    return id && density > 0 ? { id, density_t_m3: density } : null;
  });
  return species.length > 0 && species.every((s) => s !== null) ? species : null;
};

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
        label="Espécies: nome e densidade (t/m³)"
        hint="Uma por linha."
        rows={3}
        value={settings.species}
        format={(list) => list.map((s) => `${s.id} ${String(s.density_t_m3)}`).join('\n')}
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
}: {
  node: UnitNode;
  connectedPorts: Set<string>;
  classes: number;
  species: number;
  onImport: (port: string, file: File) => void;
  onCalibrate: (waterToUnderflow: number) => void;
  onChange: (data: UnitData) => void;
}) {
  const { data } = node;
  const [water, setWater] = useState(0.3);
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
      {(data.spec?.inputs ?? [])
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
      {(data.spec?.outputs ?? []).map((port) => (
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
