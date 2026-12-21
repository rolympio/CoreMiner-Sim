import { CircleAlert, Copy, DraftingCompass, FolderOpen } from 'lucide-react';
import { type ReactNode, type SyntheticEvent, useEffect, useId, useRef, useState } from 'react';
import { api } from './api/client';
import type { components } from './api/schema';
import { ConcentrationStudio } from './ConcentrationStudio';
import { format, parseMatrix, parseNumbers, problem, type Project } from './model';

type DesignRequest = components['schemas']['DesignRequest'];
type DesignResponse = components['schemas']['DesignResponse'];
type Method = DesignRequest['search_method'];
type Origin = DesignRequest['bond_wi_kwh_t']['origin'];

const ORIGINS: [Origin, string][] = [
  ['A', 'medido na amostra'],
  ['B', 'material comparável'],
  ['C', 'literatura'],
  ['D', 'hipótese de engenharia'],
  ['E', 'desconhecido'],
];

// Resumo de docs/models/metodos_de_busca.md.
const METHODS: [Method, string, string][] = [
  [
    'differential_evolution',
    'Evolução diferencial (padrão)',
    'Estocástico: usa a semente. Robusto e o mais testado neste projeto; a escolha segura para uso normal.',
  ],
  [
    'direct',
    'DIRECT',
    'Determinístico: sempre o mesmo resultado. Bom para relatório ou auditoria; demora a refinar quando o ótimo fica numa fronteira estreita.',
  ],
  [
    'shgo',
    'SHGO',
    'Determinístico, com garantia teórica se houver orçamento. Gasta o começo montando a malha: com orçamento pequeno pode terminar sem projeto viável.',
  ],
  [
    'dual_annealing',
    'Recozimento duplo',
    'Estocástico: usa a semente. Serve de segunda opinião ao lado da evolução diferencial.',
  ],
  [
    'bayesian',
    'Bayesiano (experimental)',
    'Experimental. Estocástico: usa a semente. Mais lento, sem vantagem comprovada neste benchmark.',
  ],
];
const DETERMINISTIC = new Set<Method>(['direct', 'shgo']);

const STATUS: Record<DesignResponse['status'], string> = {
  ok: 'Projeto encontrado',
  no_grinding_needed: 'Não requer moagem',
  infeasible: 'Inviável',
};

const OFFLINE = 'Núcleo indisponível. Inicie a API e tente de novo.';
const POSITIVE = 'Informe um número maior que zero.';
const PERCENT = 'Informe um número entre 0 e 100 (sem incluir os extremos).';

const DEFAULTS = {
  apertures: '1000 500 250 125 63',
  species: 'minério 3,5',
  feed: '20\n25\n20\n15\n12\n8',
  solids: '70',
  wi: '12',
  origin: 'D' as Origin,
  p80: '150',
  tolerance: '2',
  power: '',
  load: '',
  seed: '0',
  method: 'differential_evolution' as Method,
};
type Form = typeof DEFAULTS;
type Errors = Partial<Record<keyof Form, string>>;

function number(text: string): number | null {
  const clean = text.trim().replace(',', '.');
  const value = Number(clean);
  return clean !== '' && Number.isFinite(value) ? value : null;
}

/** Valida no navegador o que é simples de conferir; o resto fica com o núcleo (422/400). */
export function buildRequest(form: Form): { request?: DesignRequest; errors: Errors } {
  const errors: Errors = {};
  const positive = (key: keyof Form) => {
    const value = number(form[key]);
    if (value === null || value <= 0) errors[key] = POSITIVE;
    return value ?? 0;
  };
  const percent = (key: keyof Form) => {
    const value = number(form[key]);
    if (value === null || value <= 0 || value >= 100) errors[key] = PERCENT;
    return value ?? 0;
  };
  const optional = (key: keyof Form, max = Infinity) => {
    if (!form[key].trim()) return null;
    const value = number(form[key]);
    if (value === null || value <= 0 || value > max) {
      errors[key] =
        `Informe um número maior que zero${max < Infinity ? ` e até ${String(max)}` : ''}, ou deixe vazio.`;
    }
    return value;
  };

  const apertures = parseNumbers(form.apertures);
  if (!apertures?.every((a) => a > 0)) {
    errors.apertures = 'Informe aberturas maiores que zero, separadas por espaço.';
  }
  const species = form.species
    .split('\n')
    .filter((line) => line.trim())
    .map((line) => {
      const parts = line.trim().split(/\s+/);
      return { density_t_m3: number(parts.pop() ?? ''), id: parts.join(' ') };
    });
  if (
    species.length === 0 ||
    species.some((s) => !s.id || !s.density_t_m3 || s.density_t_m3 <= 0)
  ) {
    errors.species = 'Uma espécie por linha: nome e densidade maior que zero.';
  }
  const feed = parseMatrix(form.feed);
  const classes = (apertures?.length ?? 0) + 1;
  if (
    !feed ||
    feed.length !== classes ||
    feed.some((row) => row.length !== species.length || row.some((v) => v < 0))
  ) {
    errors.feed = `A malha tem ${String(classes)} classes: informe ${String(classes)} linhas (a última é o fundo), cada uma com ${String(species.length)} valor(es) não negativo(s), um por espécie.`;
  } else if (feed.flat().reduce((a, b) => a + b, 0) <= 0) {
    errors.feed = 'A alimentação total deve ser maior que zero.';
  }
  const solids = percent('solids');
  const wi = positive('wi');
  const p80 = positive('p80');
  const tolerance = percent('tolerance');
  const power = optional('power');
  const load = optional('load', 2000);
  const seed = number(form.seed);
  const deterministic = DETERMINISTIC.has(form.method);
  if (!deterministic && (seed === null || !Number.isInteger(seed) || seed < 0)) {
    errors.seed = 'Informe um inteiro maior ou igual a zero.';
  }
  if (Object.keys(errors).length > 0) return { errors };
  return {
    errors,
    request: {
      apertures_um: apertures ?? [],
      species: species.map((s) => ({ id: s.id, density_t_m3: s.density_t_m3 ?? 0 })),
      feed_solids_tph: feed ?? [],
      feed_solids_percent: solids,
      bond_wi_kwh_t: { value: wi, origin: form.origin },
      target_p80_um: p80,
      p80_tolerance: tolerance / 100,
      max_mill_power_kw: power,
      max_circulating_load_percent: load,
      seed: seed !== null && Number.isInteger(seed) && seed >= 0 ? seed : 0,
      search_method: form.method,
      max_confirm_simulations: 120, // padrão do núcleo; o tipo gerado exige o campo
    },
  };
}

type Wiring = { id: string; 'aria-invalid': boolean; 'aria-describedby': string };

function Field({
  label,
  unit,
  hint,
  error,
  children,
}: {
  label: string;
  unit?: string;
  hint?: ReactNode;
  error?: string | undefined;
  children: (wiring: Wiring) => ReactNode;
}) {
  const id = useId();
  return (
    <div className="field">
      <span className="field-label">
        <label htmlFor={id}>{label}</label> {unit && <em>{unit}</em>}
      </span>
      {children({ id, 'aria-invalid': Boolean(error), 'aria-describedby': `${id}-hint` })}
      <small id={`${id}-hint`} className={error ? 'error' : undefined}>
        {error ?? hint}
      </small>
    </div>
  );
}

function Rows({ caption, rows }: { caption: string; rows: [string, string][] }) {
  return (
    <table>
      <caption>{caption}</caption>
      <tbody>
        {rows.map(([name, value]) => (
          <tr key={name}>
            <th scope="row">{name}</th>
            <td>{value}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Lines({ title, lines }: { title: string; lines: string[] }) {
  const id = useId();
  if (lines.length === 0) return null;
  return (
    <section>
      <h3 id={id}>{title}</h3>
      <ul aria-labelledby={id}>
        {lines.map((line, i) => (
          <li key={`${String(i)}:${line}`}>{line}</li>
        ))}
      </ul>
    </section>
  );
}

function Result({
  result,
  request,
  onOpen,
}: {
  result: DesignResponse;
  request: DesignRequest;
  onOpen: (project: Project) => void;
}) {
  const [copied, setCopied] = useState('');
  const memory = JSON.stringify(result.memory, null, 2);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(memory);
      setCopied('Copiada.');
    } catch {
      setCopied('Não foi possível copiar; selecione o texto.');
    }
  };
  const { mill, cyclones, project } = result;
  const target = request.target_p80_um;
  const achieved = result.achieved_p80_um;
  const deviation = typeof achieved === 'number' ? ((achieved - target) / target) * 100 : null;
  const origin = ORIGINS.find(([letter]) => letter === request.bond_wi_kwh_t.origin);
  return (
    <section className="design-result" aria-label="Resultado do projeto">
      <p className="badge" data-status={result.status}>
        {STATUS[result.status]} ({result.status})
      </p>
      <p>
        Bond Wi usado: {format(request.bond_wi_kwh_t.value, 1)} kWh/t (origem{' '}
        {request.bond_wi_kwh_t.origin}: {origin?.[1]})
      </p>
      <div className="results-body">
        {mill && (
          <Rows
            caption="Moinho de bolas"
            rows={[
              ['Diâmetro (cada moinho)', `${format(mill.diameter_m)} m`],
              ['Comprimento (cada moinho)', `${format(mill.length_m)} m`],
              ['Número de moinhos', String(mill.n_mills)],
              ['Potência absorvida total', `${format(mill.absorbed_power_kw, 1)} kW`],
              ['Enchimento de bolas', `${format(mill.ball_filling * 100, 0)} %`],
              [
                'Velocidade (fração da crítica)',
                `${format(mill.critical_speed_fraction * 100, 0)} %`,
              ],
            ]}
          />
        )}
        {cyclones && (
          <Rows
            caption="Bateria de ciclones"
            rows={[
              ['Em operação', String(cyclones.n_units)],
              ['Reserva', String(cyclones.n_spare)],
              ['Diâmetro do ciclone (Dc)', `${format(cyclones.params.cyclone_cm, 1)} cm`],
              ['Vortex finder (Do)', `${format(cyclones.params.vortex_cm, 1)} cm`],
              ['Ápex (Du)', `${format(cyclones.params.apex_cm, 1)} cm`],
              ['Pressão', `${format(cyclones.pressure_kpa, 1)} kPa`],
              ['Corte corrigido (d50c)', `${format(cyclones.d50c_um, 1)} µm`],
            ]}
          />
        )}
        {result.status === 'ok' && (
          <div>
            <Rows
              caption="Circuito"
              rows={[
                ['P80 obtido', `${format(achieved, 1)} µm`],
                ['P80 alvo', `${format(target, 1)} µm`],
                [
                  'Desvio do alvo',
                  deviation === null ? '—' : `${deviation >= 0 ? '+' : ''}${format(deviation)} %`,
                ],
                ['Carga circulante', `${format(result.circulating_load_percent, 0)} %`],
                ['Energia específica', `${format(result.specific_energy_kwh_t)} kWh/t`],
                ['Verificação por Bond', `${format(result.bond_check_kwh_t)} kWh/t`],
                [
                  'Sólidos na alimentação do ciclone (final)',
                  `${format(result.cyclone_feed_solids_percent, 1)} %`,
                ],
              ]}
            />
            <small>
              Faixa aceita: P80 dentro de ±{format(request.p80_tolerance * 100, 1)} % do alvo.
            </small>
          </div>
        )}
      </div>
      {cyclones?.warnings?.map((w) => (
        <p key={w} className="warning">
          {w}
        </p>
      ))}
      <Lines
        title={result.status === 'infeasible' ? 'Por que não foi possível' : 'Diagnóstico'}
        lines={result.diagnosis ?? []}
      />
      <Lines title="Hipóteses e limites" lines={result.experimental ?? []} />
      <Lines title="Dados que faltam" lines={result.missing_data ?? []} />
      {result.status === 'ok' && project && (
        <p>
          <button
            type="button"
            onClick={() => {
              onOpen(project);
            }}
          >
            <FolderOpen aria-hidden size={16} /> Abrir na simulação
          </button>{' '}
          <small>
            O projeto substitui o atual na aba de simulação; Ctrl+Z na aba de simulação desfaz.
          </small>
        </p>
      )}
      <details>
        <summary>Memória de cálculo</summary>
        <button type="button" onClick={() => void copy()}>
          <Copy aria-hidden size={16} /> Copiar
        </button>{' '}
        <span role="status">{copied}</span>
        <pre>{memory}</pre>
      </details>
    </section>
  );
}

/** Aba "Circuit Design & Optimization": só edita a requisição e mostra o resultado do núcleo. */
export function DesignStudio({ onOpen }: { onOpen: (project: Project) => void }) {
  const [form, setForm] = useState<Form>(DEFAULTS);
  const [errors, setErrors] = useState<Errors>({});
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState('');
  const [outcome, setOutcome] = useState<{ result: DesignResponse; request: DesignRequest }>();
  const pending = useRef<AbortController | null>(null);
  useEffect(
    () => () => {
      pending.current?.abort(); // ao desmontar: ignora a resposta (o servidor continua)
    },
    [],
  );

  const deterministic = DETERMINISTIC.has(form.method);
  const method = METHODS.find(([value]) => value === form.method);
  const set = (key: keyof Form) => (event: { target: { value: string } }) => {
    setForm((old) => ({ ...old, [key]: event.target.value }));
  };

  const submit = async (event: SyntheticEvent) => {
    event.preventDefault();
    const { request, errors: found } = buildRequest(form);
    setErrors(found);
    if (!request) return;
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setFailure('');
    try {
      const { data, error } = await api.POST('/api/design/grinding', {
        body: request,
        signal: controller.signal,
      });
      if (controller.signal.aborted) return;
      if (data) setOutcome({ result: data, request });
      else {
        setOutcome(undefined);
        setFailure(problem(error).message);
      }
    } catch {
      if (controller.signal.aborted) return;
      setFailure(OFFLINE);
    }
    setBusy(false);
  };

  return (
    <>
      <div className="design">
        <form noValidate onSubmit={(event) => void submit(event)} aria-label="Dados do projeto">
          <h2>Projeto inverso: moagem em circuito fechado</h2>
          <p className="warning">
            Estimativa preliminar de engenharia; não validada com dados de planta.
          </p>
          <Field
            label="Malha (aberturas)"
            unit="µm"
            hint="Da maior para a menor, separadas por espaço."
            error={errors.apertures}
          >
            {(w) => <input {...w} value={form.apertures} onChange={set('apertures')} />}
          </Field>
          <Field
            label="Espécies (nome e densidade)"
            unit="t/m³"
            hint="Uma por linha, ex.: minério 3,5."
            error={errors.species}
          >
            {(w) => <textarea {...w} rows={2} value={form.species} onChange={set('species')} />}
          </Field>
          <Field
            label="Alimentação nova (sólidos por classe)"
            unit="t/h"
            hint="Uma linha por classe, da maior para o fundo; uma coluna por espécie. Pode colar da planilha."
            error={errors.feed}
          >
            {(w) => <textarea {...w} rows={7} value={form.feed} onChange={set('feed')} />}
          </Field>
          <Field label="Sólidos da alimentação nova" unit="% em massa" error={errors.solids}>
            {(w) => (
              <input {...w} inputMode="decimal" value={form.solids} onChange={set('solids')} />
            )}
          </Field>
          <div className="field-row">
            <Field label="Bond Wi" unit="kWh/t" error={errors.wi}>
              {(w) => <input {...w} inputMode="decimal" value={form.wi} onChange={set('wi')} />}
            </Field>
            <Field label="Origem do Wi">
              {(w) => (
                <select {...w} value={form.origin} onChange={set('origin')}>
                  {ORIGINS.map(([letter, text]) => (
                    <option key={letter} value={letter}>
                      {letter} {text}
                    </option>
                  ))}
                </select>
              )}
            </Field>
          </div>
          <Field label="P80 alvo" unit="µm" error={errors.p80}>
            {(w) => <input {...w} inputMode="decimal" value={form.p80} onChange={set('p80')} />}
          </Field>
          <Field label="Tolerância do P80" unit="%" hint="Padrão 2%." error={errors.tolerance}>
            {(w) => (
              <input
                {...w}
                inputMode="decimal"
                value={form.tolerance}
                onChange={set('tolerance')}
              />
            )}
          </Field>
          <Field
            label="Potência máxima do moinho"
            unit="kW"
            hint="Opcional; vazio = sem limite."
            error={errors.power}
          >
            {(w) => <input {...w} inputMode="decimal" value={form.power} onChange={set('power')} />}
          </Field>
          <Field
            label="Carga circulante máxima"
            unit="%"
            hint="É um limite máximo; padrão 400% (hipótese, origem D). Vazio usa o padrão."
            error={errors.load}
          >
            {(w) => <input {...w} inputMode="decimal" value={form.load} onChange={set('load')} />}
          </Field>
          <Field label="Método de busca" hint={method?.[2]}>
            {(w) => (
              <select {...w} value={form.method} onChange={set('method')}>
                {METHODS.map(([value, name]) => (
                  <option key={value} value={value}>
                    {name}
                  </option>
                ))}
              </select>
            )}
          </Field>
          <p>
            <small>O orçamento de busca é fixo (624 avaliações) nesta versão.</small>
          </p>
          <Field
            label="Semente"
            hint={
              deterministic
                ? 'Método determinístico: a semente não é usada.'
                : 'Mesma semente, mesmo resultado.'
            }
            error={errors.seed}
          >
            {(w) => (
              <input
                {...w}
                inputMode="numeric"
                disabled={deterministic}
                value={form.seed}
                onChange={set('seed')}
              />
            )}
          </Field>
          <button type="submit" className="primary" disabled={busy} aria-busy={busy}>
            <DraftingCompass aria-hidden size={16} /> Projetar
          </button>
          {busy && (
            <p role="status">
              Projetando… A busca pode levar de segundos a minutos; não há cancelamento nesta
              versão.
            </p>
          )}
        </form>
        <div className="design-output">
          {failure && (
            <p role="alert" className="error">
              <CircleAlert aria-hidden size={16} /> {failure}
            </p>
          )}
          {outcome ? (
            <Result result={outcome.result} request={outcome.request} onOpen={onOpen} />
          ) : (
            !failure && <p>Preencha os dados e clique em “Projetar”.</p>
          )}
        </div>
      </div>
      <ConcentrationStudio onOpen={onOpen} />
    </>
  );
}
