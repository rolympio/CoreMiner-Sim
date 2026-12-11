import { useState } from 'react';
import { TextField } from './Fields';
import { Grid } from './Grid';
import { HELP, PELLET_SIZES } from './help';
import { classLabels, fromUm, type SizeUnit, toUm } from './size';
import { GLYPH_NAMES } from './icons';
import {
  type Feed,
  formatNumbers,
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

/** "nome densidade", "nome densidade Fe%" ou "nome densidade Fe% SiO2%" (use "-" para omitir Fe%). */
const parseSpecies = (text: string): Settings['species'] | null => {
  const lines = text.split('\n').filter((line) => line.trim());
  const species = lines.map((line) => {
    const parts = line.trim().split(/\s+/);
    const tokens: (number | null)[] = [];
    while (parts.length > 1 && tokens.length < 3) {
      const last = parts.at(-1);
      if (last === '-') {
        tokens.unshift(null);
        parts.pop();
        continue;
      }
      const value = Number(last?.replace(',', '.'));
      if (!Number.isFinite(value)) break;
      tokens.unshift(value);
      parts.pop();
    }
    const [density, fe, sio2] = tokens;
    if (typeof density !== 'number' || !(density > 0)) return null;
    if (tokens.length === 2 && fe === null) return null;
    const base = { id: parts.join(' '), density_t_m3: density };
    return {
      ...base,
      ...(typeof fe === 'number' ? { fe_percent: fe } : {}),
      ...(typeof sio2 === 'number' ? { sio2_percent: sio2 } : {}),
    };
  });
  return species.length > 0 && species.every((s) => s !== null) ? species : null;
};

const formatSpecies = (list: Settings['species']) =>
  list
    .map((s) => {
      const hasFe = typeof s.fe_percent === 'number';
      const hasSio2 = typeof s.sio2_percent === 'number';
      if (hasSio2) {
        return [s.id, s.density_t_m3, hasFe ? s.fe_percent : '-', s.sio2_percent].join(' ');
      }
      return hasFe
        ? [s.id, s.density_t_m3, s.fe_percent].join(' ')
        : `${s.id} ${String(s.density_t_m3)}`;
    })
    .join('\n');

export function ProjectSettings({
  settings,
  unit,
  onChange,
}: {
  settings: Settings;
  unit: SizeUnit;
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
        key={unit}
        label="Peneiras da análise granulométrica"
        unit={unit}
        hint="Aberturas da maior para a menor, separadas por espaço. O que passa na última é o fundo."
        value={settings.apertures_um.map((v) => fromUm(v, unit))}
        format={formatNumbers}
        parse={parseNumbers}
        onChange={(values) => {
          onChange({ ...settings, apertures_um: values.map((v) => toUm(v, unit)) });
        }}
      />
      <TextField
        label="Minerais (espécies)"
        unit="nome densidade Fe% SiO₂%"
        hint="Um por linha. Densidade em t/m³; teores opcionais (use - para omitir Fe%). Ex.: quartzo 2,65 - 100"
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

type Axes = { classes: string[]; species: string[]; outputs: string[] };

function ParamField({
  name,
  schema,
  value,
  axes,
  own,
  onChange,
}: {
  own: boolean;
  name: string;
  schema: ParamSchema;
  value: unknown;
  axes: Axes;
  onChange: (value: unknown) => void;
}) {
  // No modelo do usuário o nome é dele: não vale a explicação (nem o cm) dos nativos.
  const known = own ? undefined : HELP[name];
  const label = known?.label ?? schema.description ?? name;
  const hint = known?.help ?? schema.description ?? '';
  const pellet = !own && PELLET_SIZES.has(name);
  const raw = schema.unit === '-' ? 'sem unidade' : (schema.unit ?? 'sem unidade');
  const unit = pellet ? 'cm' : (known?.unit ?? raw);

  if (schema.type === 'array' && schema.items?.type === 'string') {
    return (
      <TextField
        label={label}
        unit={unit}
        hint={hint}
        rows={3}
        value={(value ?? []) as string[]}
        format={(list) => list.join('\n')}
        parse={(text) => {
          const names = text.split('\n').flatMap((l) => (l.trim() ? [l.trim()] : []));
          return names.length > 0 && new Set(names).size === names.length ? names : null;
        }}
        onChange={onChange}
      />
    );
  }
  if (schema.type === 'array' && schema.items?.type === 'array') {
    const matrix = (value ?? []) as number[][];
    // "recovery" é saída × mineral; a quebra do moinho é classe × classe.
    const rows = name === 'recovery' ? axes.outputs : axes.classes;
    const columns =
      name !== 'recovery'
        ? axes.classes
        : (matrix[0]?.length ?? 1) === 1
          ? ['todos']
          : axes.species;
    return (
      <Grid
        label={label}
        unit={unit}
        help={hint}
        rows={rows}
        columns={columns}
        values={matrix}
        onChange={onChange}
      />
    );
  }
  if (schema.type === 'array') {
    const list = (value ?? []) as number[];
    const rows =
      name === 'selection_per_h' ? axes.classes : name === 'water' ? axes.outputs : axes.species;
    return (
      <Grid
        label={label}
        unit={unit}
        help={hint}
        rows={rows}
        columns={['valor']}
        values={rows.map((_, i) => [list[i] ?? 0])}
        onChange={(next) => {
          onChange(next.map((line) => line[0] ?? 0));
        }}
      />
    );
  }
  const number = (value ?? schema.default ?? 0) as number;
  return (
    <TextField
      label={label}
      unit={unit}
      hint={hint}
      value={pellet ? fromUm(number, 'cm') : number}
      format={(v) => String(v)}
      parse={one}
      onChange={(v) => {
        onChange(pellet ? toUm(v, 'cm') : v);
      }}
    />
  );
}

export function UnitInspector({
  node,
  connectedPorts,
  apertures,
  unit,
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
  apertures: number[];
  unit: SizeUnit;
  species: string[];
  onImport: (port: string, file: File) => void;
  onCalibrate: (waterToUnderflow: number, pressureKpa?: number) => void;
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
  const [pressure, setPressure] = useState<number | undefined>(undefined);
  const [tag, setTag] = useState(node.id);
  const [taken, setTaken] = useState(false);
  const properties = (data.spec?.params_schema['properties'] ?? {}) as Record<string, ParamSchema>;
  const setFeed = (port: string, feed: Feed | null) => {
    const others = Object.entries(data.feeds).filter(([key]) => key !== port);
    onChange({ ...data, feeds: Object.fromEntries(feed ? [...others, [port, feed]] : others) });
  };
  const classes = classLabels(apertures, unit);
  const axes = { classes, species, outputs: ports.outputs };
  const emptyFeed = (): Feed => ({
    solids_tph: classes.map(() => species.map(() => 0)),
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
      <h3>Parâmetros</h3>
      {Object.entries(properties).map(([name, schema]) => (
        <ParamField
          key={name}
          name={name}
          own={data.type.startsWith('usuario.')}
          schema={schema}
          value={data.params[name]}
          axes={axes}
          onChange={(value) => {
            onChange({ ...data, params: { ...data.params, [name]: value } });
          }}
        />
      ))}
      {(data.type === 'grinding.plitt_cyclone' ||
        data.type === 'classification.cyclone_battery') && (
        <fieldset>
          <legend>Calibrar F1–F4</legend>
          <p>Informe antes a passante medida na saída underflow.</p>
          <TextField
            label="Fração da água ao underflow (medida)"
            value={water}
            format={(v) => String(v)}
            parse={one}
            onChange={setWater}
          />
          <TextField<number | undefined>
            label="Pressão medida (opcional)"
            unit="kPa"
            hint="Opcional: calibra também o fator de pressão F4."
            value={pressure}
            format={(v) => (v === undefined ? '' : String(v))}
            parse={(text) => {
              if (text.trim() === '') return undefined;
              const value = one(text);
              return value !== null && value > 0 ? value : null;
            }}
            onChange={setPressure}
          />
          <button
            type="button"
            onClick={() => {
              onCalibrate(water, pressure);
            }}
          >
            Calibrar
          </button>
        </fieldset>
      )}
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
              <Grid
                label="Sólidos por tamanho e mineral"
                unit="t/h"
                help={`Linhas: faixas de tamanho (${unit}). Colunas: minerais.`}
                rows={classes}
                columns={species}
                values={feed.solids_tph}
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
                label="Água"
                unit="t/h"
                hint="Vazão de água que entra junto (1 t/h ≈ 1 m³/h)."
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
      <details>
        <summary>Dados medidos (para comparar)</summary>
        {ports.outputs.map((port) => (
          <TextField
            key={`${port} ${unit}`}
            label={`Medido na saída ${port}`}
            unit="% passante"
            hint={`${String(apertures.length)} valores, um para cada peneira, da maior para a menor. Vazio remove.`}
            value={data.measured?.[port] ?? []}
            format={formatNumbers}
            parse={(text) => (text.trim() === '' ? [] : parsePassing(text, apertures.length))}
            onChange={(values) => {
              const others = Object.entries(data.measured ?? {}).filter(([key]) => key !== port);
              const next = values.length > 0 ? [...others, [port, values] as const] : others;
              onChange({ ...data, measured: Object.fromEntries(next) });
            }}
          />
        ))}
      </details>
      <details>
        <summary>Desenho e meus equipamentos</summary>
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
      </details>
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
    </>
  );
}
