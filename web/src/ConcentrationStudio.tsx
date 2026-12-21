import { CircleAlert, FolderOpen, Workflow } from 'lucide-react';
import { type ReactNode, type SyntheticEvent, useEffect, useId, useRef, useState } from 'react';
import { api } from './api/client';
import type { components } from './api/schema';
import { format, parseMatrix, parseNumbers, problem, type Project } from './model';

type Request = components['schemas']['ConcentrationRequest'];
type Response_ = components['schemas']['ConcentrationResponse'];
type Technology = NonNullable<Request['allowed_technologies']>[number];
type Method = Request['search_method'];
type Origin = Request['bond_wi_kwh_t']['origin'];

const ORIGINS: [Origin, string][] = [
  ['A', 'medido na amostra'],
  ['B', 'material comparável'],
  ['C', 'literatura'],
  ['D', 'hipótese de engenharia'],
  ['E', 'desconhecido'],
];
const METHODS: [Method, string][] = [
  ['differential_evolution', 'Evolução diferencial (padrão)'],
  ['direct', 'DIRECT (determinístico)'],
  ['shgo', 'SHGO (determinístico)'],
  ['dual_annealing', 'Recozimento duplo'],
  ['bayesian', 'Bayesiano, experimental'],
];
const DETERMINISTIC = new Set<Method>(['direct', 'shgo']);
const TECHNOLOGIES: [Technology, string][] = [
  ['magnetic', 'Separação magnética'],
  ['spiral', 'Espiral'],
  ['flotation', 'Flotação'],
  ['deslime', 'Deslamagem'],
  ['regrind', 'Remoagem'],
];
const STATUS: Record<Response_['status'], string> = {
  ok: 'Projeto encontrado',
  no_feasible: 'Nenhum circuito viável',
  infeasible_request: 'Pedido inviável',
};
const STOPPED: Record<NonNullable<Response_['stopped_by']>, string> = {
  time: 'o orçamento de tempo',
  max_candidates: 'o máximo de candidatos',
};

const MAX_APERTURES = 20; // espelha SYNTHESIS_MAX_APERTURES do servidor
const OFFLINE = 'Núcleo indisponível. Inicie a API e tente de novo.';
const POSITIVE = 'Informe um número maior que zero.';
const PERCENT = 'Informe um número entre 0 e 100 (sem incluir o zero).';
const INTEGER = 'Informe um inteiro maior ou igual a zero.';
const TWO_SPECIES =
  'Informe exatamente duas espécies, uma por linha: nome, densidade, Fe % e SiO₂ %.';

const ALL = TECHNOLOGIES.map(([id]) => id);
const DEFAULTS = {
  apertures: '1000 500 250 125 63',
  species: 'magnetita 5,2 72,4 0,5\nganga 2,65 0,5 95',
  feed: '8 6\n14 10\n22 12\n20 10\n10 6\n6 4',
  solids: '35',
  wi: '12',
  origin: 'D' as Origin,
  minFe: '65',
  maxSio2: '6',
  p80: '150',
  recovery: '',
  flotation: '2',
  scavengers: '1',
  regrinds: '1',
  method: 'differential_evolution' as Method,
  seed: '0',
  evaluations: '30',
  candidates: '60',
  time: '300',
};
type Form = typeof DEFAULTS;
type Errors = Partial<Record<keyof Form, string>>;

function number(text: string): number | null {
  const clean = text.trim().replace(',', '.');
  const value = Number(clean);
  return clean !== '' && Number.isFinite(value) ? value : null;
}

/** Valida no navegador o que é simples de conferir; o resto fica com o núcleo (422/400). */
export function buildRequest(
  form: Form,
  allowed: Technology[],
  forbidden: Technology[],
): { request?: Request; errors: Errors } {
  const errors: Errors = {};
  const positive = (key: keyof Form) => {
    const value = number(form[key]);
    if (value === null || value <= 0) errors[key] = POSITIVE;
    return value ?? 0;
  };
  const percent = (key: keyof Form) => {
    const value = number(form[key]);
    if (value === null || value <= 0 || value > 100) errors[key] = PERCENT;
    return value ?? 0;
  };
  const integer = (key: keyof Form, minimum: number) => {
    const value = number(form[key]);
    if (value === null || !Number.isInteger(value) || value < minimum) {
      errors[key] = minimum > 0 ? 'Informe um inteiro maior que zero.' : INTEGER;
    }
    return value ?? 0;
  };

  const apertures = parseNumbers(form.apertures);
  if (!apertures?.every((a) => a > 0)) {
    errors.apertures = 'Informe aberturas maiores que zero, separadas por espaço.';
  } else if (apertures.length > MAX_APERTURES) {
    errors.apertures = `A síntese aceita no máximo ${String(MAX_APERTURES)} aberturas (informadas ${String(apertures.length)}).`;
  }
  const species = form.species
    .split('\n')
    .filter((line) => line.trim())
    .map((line) => {
      const parts = line.trim().split(/\s+/);
      const sio2 = number(parts.pop() ?? '');
      const fe = number(parts.pop() ?? '');
      const density = number(parts.pop() ?? '');
      return { id: parts.join(' '), density, fe, sio2 };
    });
  if (species.length !== 2) errors.species = TWO_SPECIES;
  else if (
    species.some(
      (s) =>
        !s.id ||
        !s.density ||
        s.density <= 0 ||
        s.fe === null ||
        s.sio2 === null ||
        s.fe < 0 ||
        s.fe > 100 ||
        s.sio2 < 0 ||
        s.sio2 > 100,
    )
  ) {
    errors.species = `${TWO_SPECIES} Densidade maior que zero; teores entre 0 e 100.`;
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
  const minFe = percent('minFe');
  const maxSio2 = percent('maxSio2');
  const p80 = positive('p80');
  let recovery: number | null = null;
  if (form.recovery.trim()) recovery = percent('recovery');
  const flotation = integer('flotation', 0);
  const scavengers = integer('scavengers', 0);
  const regrinds = integer('regrinds', 0);
  const evaluations = integer('evaluations', 1);
  const candidates = integer('candidates', 1);
  const time = positive('time');
  const seed = number(form.seed);
  if (!DETERMINISTIC.has(form.method) && (seed === null || !Number.isInteger(seed) || seed < 0)) {
    errors.seed = INTEGER;
  }
  if (allowed.length === 0) errors.method = 'Permita ao menos uma tecnologia.';
  if (Object.keys(errors).length > 0) return { errors };
  return {
    errors,
    request: {
      apertures_um: apertures ?? [],
      species: species.map((s) => ({
        id: s.id,
        density_t_m3: s.density ?? 0,
        fe_percent: s.fe ?? 0,
        sio2_percent: s.sio2 ?? 0,
      })),
      feed_solids_tph: feed ?? [],
      feed_solids_percent: solids,
      bond_wi_kwh_t: { value: wi, origin: form.origin },
      min_fe_percent: minFe,
      max_sio2_percent: maxSio2,
      product_p80_um: p80,
      min_fe_recovery_percent: recovery,
      allowed_technologies: allowed.length === ALL.length ? null : allowed,
      forbidden_technologies: forbidden,
      max_flotation_stages: flotation,
      max_scavengers: scavengers,
      max_regrinds: regrinds,
      search_method: form.method,
      seed: seed !== null && Number.isInteger(seed) && seed >= 0 ? seed : 0,
      evaluations_per_candidate: evaluations,
      max_candidates: candidates,
      time_budget_s: time,
    },
  };
}

type Wiring = { id: string; 'aria-invalid': boolean; 'aria-describedby': string };

// Mesmo desenho do Field da DesignStudio (duplicado para não criar importação circular).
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

function Lines({ title, lines }: { title: string; lines: string[] }) {
  const id = useId();
  if (lines.length === 0) return null;
  return (
    <section>
      <h4 id={id}>{title}</h4>
      <ul aria-labelledby={id}>
        {lines.map((line, i) => (
          <li key={`${String(i)}:${line}`}>{line}</li>
        ))}
      </ul>
    </section>
  );
}

function Technologies({
  legend,
  prefix,
  selected,
  onToggle,
}: {
  legend: string;
  prefix: string;
  selected: Technology[];
  onToggle: (id: Technology) => void;
}) {
  return (
    <fieldset>
      <legend>{legend}</legend>
      {TECHNOLOGIES.map(([id, name]) => (
        <label key={id} className="check">
          <input
            type="checkbox"
            aria-label={`${prefix}: ${name}`}
            checked={selected.includes(id)}
            onChange={() => {
              onToggle(id);
            }}
          />{' '}
          {name}
        </label>
      ))}
    </fieldset>
  );
}

const toggle = (list: Technology[], id: Technology) =>
  ALL.filter((t) => (t === id ? !list.includes(t) : list.includes(t)));

function Result({ result, onOpen }: { result: Response_; onOpen: (project: Project) => void }) {
  const alternatives = result.alternatives ?? [];
  const pareto = new Set(result.pareto_ids ?? []);
  const rejected = result.rejected ?? [];
  const canOpen = result.status !== 'infeasible_request';
  const memory = JSON.stringify(result.memory, null, 2);
  return (
    <section className="design-result" aria-label="Resultado da síntese">
      <p className="badge" data-status={result.status}>
        {STATUS[result.status]} ({result.status})
      </p>
      {result.stopped_by && (
        <p className="warning">
          A busca parou por {STOPPED[result.stopped_by]}: lista cortada, não prova inviabilidade.
          Aumente o orçamento ou reduza o espaço de busca para explorar mais.
        </p>
      )}
      <Lines title="Diagnóstico" lines={result.diagnosis ?? []} />
      {alternatives.length > 0 && (
        <table>
          <caption>Alternativas ranqueadas</caption>
          <thead>
            <tr>
              <th scope="col">Posição</th>
              <th scope="col">Circuito</th>
              <th scope="col">Fe (%)</th>
              <th scope="col">SiO₂ (%)</th>
              <th scope="col">Recuperação de Fe (%)</th>
              <th scope="col">Energia de cominuição (kWh/t)</th>
              <th scope="col">Pareto</th>
              <th scope="col">Topologia</th>
              <th scope="col">Projeto</th>
            </tr>
          </thead>
          <tbody>
            {alternatives.map((alt, i) => (
              <tr key={alt.topology_id}>
                <td>{i + 1}</td>
                <td>{alt.description}</td>
                <td>{format(alt.metrics.fe_grade_percent)}</td>
                <td>{format(alt.metrics.sio2_grade_percent)}</td>
                <td>{format(alt.metrics.fe_recovery_percent)}</td>
                <td>{format(alt.metrics.comminution_energy_kwh_t)}</td>
                <td>{pareto.has(alt.topology_id) ? 'Pareto' : ''}</td>
                <td>
                  <code>{alt.topology_id}</code>
                </td>
                <td>
                  {canOpen && (
                    <button
                      type="button"
                      aria-label={`Abrir na simulação: alternativa ${String(i + 1)}`}
                      onClick={() => {
                        onOpen(alt.project);
                      }}
                    >
                      <FolderOpen aria-hidden size={16} /> Abrir na simulação
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      {alternatives.length > 0 && canOpen && (
        <small>
          Abrir substitui o projeto da aba de simulação; Ctrl+Z na aba de simulação desfaz. “Pareto”
          marca as alternativas não dominadas em teor, recuperação e energia.
        </small>
      )}
      {rejected.length > 0 && (
        <details>
          <summary>Candidatos rejeitados ({rejected.length})</summary>
          <ul>
            {rejected.map((r) => (
              <li key={r.topology_id}>
                <strong>{r.description}</strong> (<code>{r.topology_id}</code>): {r.reason}
              </li>
            ))}
          </ul>
        </details>
      )}
      <Lines title="Hipóteses e limites" lines={result.experimental ?? []} />
      <Lines title="Dados que faltam" lines={result.missing_data ?? []} />
      <details>
        <summary>Memória de cálculo</summary>
        <pre>{memory}</pre>
      </details>
    </section>
  );
}

/** Seção "Síntese de circuitos de concentração": edita o pedido e mostra o resultado do núcleo. */
export function ConcentrationStudio({ onOpen }: { onOpen: (project: Project) => void }) {
  const [form, setForm] = useState<Form>(DEFAULTS);
  const [allowed, setAllowed] = useState<Technology[]>(ALL);
  const [forbidden, setForbidden] = useState<Technology[]>([]);
  const [errors, setErrors] = useState<Errors>({});
  const [busy, setBusy] = useState(false);
  const [failure, setFailure] = useState('');
  const [result, setResult] = useState<Response_>();
  const pending = useRef<AbortController | null>(null);
  useEffect(
    () => () => {
      pending.current?.abort(); // ao desmontar: ignora a resposta (o servidor continua)
    },
    [],
  );
  const headingId = useId();
  const set = (key: keyof Form) => (event: { target: { value: string } }) => {
    setForm((old) => ({ ...old, [key]: event.target.value }));
  };
  const text =
    (key: keyof Form, mode: 'decimal' | 'numeric' = 'decimal') =>
    (w: Wiring) => <input {...w} inputMode={mode} value={form[key]} onChange={set(key)} />;

  const submit = async (event: SyntheticEvent) => {
    event.preventDefault();
    const { request, errors: found } = buildRequest(form, allowed, forbidden);
    setErrors(found);
    if (!request) return;
    pending.current?.abort();
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true);
    setFailure('');
    try {
      const { data, error } = await api.POST('/api/design/concentration', {
        body: request,
        signal: controller.signal,
      });
      if (controller.signal.aborted) return;
      if (data) setResult(data);
      else {
        setResult(undefined);
        setFailure(problem(error).message);
      }
    } catch {
      if (controller.signal.aborted) return;
      setFailure(OFFLINE);
    }
    setBusy(false);
  };

  return (
    <section className="design concentration" aria-labelledby={headingId}>
      <form noValidate onSubmit={(event) => void submit(event)} aria-label="Dados da síntese">
        <h2 id={headingId}>Síntese de circuitos de concentração</h2>
        <p className="warning">
          Estimativa preliminar de engenharia; não validada com dados de planta. A energia mostrada
          é só a cominuição (moagem e remoagem), sem bombeamento nem separação, e o ranking é
          comparativo entre as alternativas, não uma previsão de planta.
        </p>
        <Field
          label="Malha da concentração (aberturas)"
          unit="µm"
          hint="Da maior para a menor, separadas por espaço."
          error={errors.apertures}
        >
          {text('apertures')}
        </Field>
        <Field
          label="Espécies (nome, densidade, Fe %, SiO₂ %)"
          hint="Limitação desta versão: exatamente duas espécies (rica e ganga), uma por linha, ex.: magnetita 5,2 72,4 0,5."
          error={errors.species}
        >
          {(w) => <textarea {...w} rows={2} value={form.species} onChange={set('species')} />}
        </Field>
        <Field
          label="Alimentação da concentração (sólidos por classe)"
          unit="t/h"
          hint="Uma linha por classe, da maior para o fundo; uma coluna por espécie."
          error={errors.feed}
        >
          {(w) => <textarea {...w} rows={7} value={form.feed} onChange={set('feed')} />}
        </Field>
        <Field
          label="Sólidos da alimentação da concentração"
          unit="% em massa"
          error={errors.solids}
        >
          {text('solids')}
        </Field>
        <div className="field-row">
          <Field label="Bond Wi (concentração)" unit="kWh/t" error={errors.wi}>
            {text('wi')}
          </Field>
          <Field label="Origem do Wi (concentração)">
            {(w) => (
              <select {...w} value={form.origin} onChange={set('origin')}>
                {ORIGINS.map(([letter, name]) => (
                  <option key={letter} value={letter}>
                    {letter} {name}
                  </option>
                ))}
              </select>
            )}
          </Field>
        </div>
        <Field label="Fe mínimo no produto" unit="%" error={errors.minFe}>
          {text('minFe')}
        </Field>
        <Field label="SiO₂ máximo no produto" unit="%" error={errors.maxSio2}>
          {text('maxSio2')}
        </Field>
        <Field
          label="P80 do produto"
          unit="µm"
          hint="A moagem primária é projetada para este P80 e pode ser inviável com a cinética de exemplo (origem D); o caso itabirito real de 45 µm não é atingível com ela."
          error={errors.p80}
        >
          {text('p80')}
        </Field>
        <Field
          label="Recuperação mínima de Fe"
          unit="%"
          hint="Opcional; vazio = sem exigência."
          error={errors.recovery}
        >
          {text('recovery')}
        </Field>
        <Technologies
          legend="Tecnologias permitidas"
          prefix="Permitida"
          selected={allowed}
          onToggle={(id) => {
            setAllowed((old) => toggle(old, id));
          }}
        />
        <Technologies
          legend="Tecnologias proibidas"
          prefix="Proibida"
          selected={forbidden}
          onToggle={(id) => {
            setForbidden((old) => toggle(old, id));
          }}
        />
        {errors.method && (
          <p role="alert" className="error">
            {errors.method}
          </p>
        )}
        <div className="field-row">
          <Field label="Máximo de estágios de flotação" error={errors.flotation}>
            {text('flotation', 'numeric')}
          </Field>
          <Field label="Máximo de scavengers" error={errors.scavengers}>
            {text('scavengers', 'numeric')}
          </Field>
          <Field label="Máximo de remoagens" error={errors.regrinds}>
            {text('regrinds', 'numeric')}
          </Field>
        </div>
        <Field label="Método de busca da síntese">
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
        <Field
          label="Semente da síntese"
          hint={DETERMINISTIC.has(form.method) ? 'Ignorada: o método é determinístico.' : undefined}
          error={errors.seed}
        >
          {(w) => (
            <input
              {...w}
              inputMode="numeric"
              disabled={DETERMINISTIC.has(form.method)}
              value={form.seed}
              onChange={set('seed')}
            />
          )}
        </Field>
        <Field
          label="Avaliações por candidato"
          hint="Nominais, no mínimo uma população da evolução diferencial por candidato. Teto do servidor: 100 (valor maior é reduzido e informado no resultado)."
          error={errors.evaluations}
        >
          {text('evaluations', 'numeric')}
        </Field>
        <Field label="Máximo de candidatos" error={errors.candidates}>
          {text('candidates', 'numeric')}
        </Field>
        <Field
          label="Orçamento de tempo"
          unit="s"
          hint="Teto do servidor: 300 s (valor maior é reduzido e informado no resultado). O tempo do projeto da moagem primária é descontado deste orçamento (a moagem não é interrompida) e o teto só é conferido entre candidatos: a chamada pode passar dele em um candidato."
          error={errors.time}
        >
          {text('time')}
        </Field>
        <button type="submit" className="primary" disabled={busy} aria-busy={busy}>
          <Workflow aria-hidden size={16} /> Sintetizar circuitos
        </button>
        {busy && (
          <p role="status">
            Sintetizando… pode levar vários minutos; não há cancelamento nem progresso nesta versão.
          </p>
        )}
      </form>
      <div className="design-output">
        {failure && (
          <p role="alert" className="error">
            <CircleAlert aria-hidden size={16} /> {failure}
          </p>
        )}
        {result ? (
          <Result result={result} onOpen={onOpen} />
        ) : (
          !failure && <p>Preencha os dados e clique em “Sintetizar circuitos”.</p>
        )}
      </div>
    </section>
  );
}
