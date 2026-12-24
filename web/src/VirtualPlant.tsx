import { Download, Pause, Play, RotateCcw, SkipForward, Square } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { api } from './api/client';
import type { components } from './api/schema';
import type { Project } from './model';

type Status = components['schemas']['VirtualPlantStatus'];
type Tag = components['schemas']['VirtualPlantTag'];
type History = components['schemas']['VirtualPlantHistory'];
type WriteRecord = components['schemas']['VirtualPlantWriteRecord'];
type Config = components['schemas']['VirtualPlantConfig'];

const OFFLINE = 'Núcleo indisponível. Inicie a API e tente de novo.';
const COLORS = ['#4c9be0', '#f0c05e', '#6bd3a5', '#ff8b6b', '#c39bff', '#9aa5b1'];
export const MAX_TREND = 6;

export const DEFAULT_CONFIG: Config = {
  format_version: 1,
  settings: {
    step_s: 1,
    actuator_tau_s: 5,
    sensor_tau_s: 2,
    sensor_noise_relative: 0.01,
    disturbance_relative: 0,
    seed: 42,
  },
  controls: [],
  faults: [],
  events: [],
  ua: true,
  da: true,
  ua_port: 4840,
  speed: 1,
};

export function parseConfig(text: string): Config {
  const data: unknown = JSON.parse(text);
  if (
    typeof data !== 'object' ||
    data === null ||
    !('format_version' in data) ||
    data.format_version !== 1
  ) {
    throw new Error('Arquivo de configuração inválido (format_version 1 esperado).');
  }
  return { ...DEFAULT_CONFIG, ...(data as Config) };
}

function Trend({ history, tags }: { history: History | null; tags: string[] }) {
  if (!history || history.time_s.length < 2 || tags.length === 0) {
    return <p>Selecione até {MAX_TREND} tags e inicie a simulação para ver a tendência.</p>;
  }
  const width = 640;
  const height = 180;
  const t0 = history.time_s[0] ?? 0;
  const t1 = history.time_s[history.time_s.length - 1] ?? 1;
  return (
    <svg role="img" aria-label="Tendência das tags selecionadas" viewBox="0 0 640 180">
      {tags.map((tag, k) => {
        const values = history.series[tag] ?? [];
        const finite = values.filter((v): v is number => v !== null);
        if (finite.length < 2) return null;
        const lo = Math.min(...finite);
        const hi = Math.max(...finite);
        const span = hi - lo || 1;
        const points = values
          .map((v, i) =>
            v === null
              ? null
              : [
                  (((history.time_s[i] ?? t0) - t0) / (t1 - t0 || 1)) * width,
                  height - 8 - ((v - lo) / span) * (height - 16),
                ].join(','),
          )
          .filter((p): p is string => p !== null)
          .join(' ');
        return (
          <polyline
            key={tag}
            fill="none"
            stroke={COLORS[k % COLORS.length]}
            strokeWidth="1.5"
            points={points}
          />
        );
      })}
    </svg>
  );
}

/** Aba Virtual Plant / Simulação Dinâmica: sessão, tags, escrita, tendência e exportação. */
export function VirtualPlant({ project }: { project: Project }) {
  const [config, setConfig] = useState<Config>(DEFAULT_CONFIG);
  const [status, setStatus] = useState<Status | null>(null);
  const [tags, setTags] = useState<Tag[]>([]);
  const [writes, setWrites] = useState<WriteRecord[]>([]);
  const [history, setHistory] = useState<History | null>(null);
  const [query, setQuery] = useState('');
  const [group, setGroup] = useState('');
  const [trend, setTrend] = useState<string[]>([]);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [message, setMessage] = useState('');
  const active = status?.active ?? false;

  const refresh = useCallback(async () => {
    try {
      const st = await api.GET('/api/virtual-plant/status');
      if (!st.data) return;
      setStatus(st.data);
      if (!st.data.active) return;
      const rows = await api.GET('/api/virtual-plant/tags', {
        params: { query: { q: query, group } },
      });
      if (rows.data) setTags(rows.data);
      const log = await api.GET('/api/virtual-plant/writes');
      if (log.data) setWrites(log.data.slice(-8));
      if (trend.length > 0) {
        const hist = await api.GET('/api/virtual-plant/history', {
          params: { query: { tags: trend, points: 300 } },
        });
        if (hist.data) setHistory(hist.data);
      }
    } catch {
      setMessage(OFFLINE);
    }
  }, [query, group, trend]);

  useEffect(() => {
    const first = globalThis.setTimeout(() => void refresh(), 0);
    const id = globalThis.setInterval(() => void refresh(), 1000);
    return () => {
      globalThis.clearTimeout(first);
      globalThis.clearInterval(id);
    };
  }, [refresh]);

  const fail = (error: unknown) => {
    const body = error as { message?: string; detail?: string } | undefined;
    setMessage(body?.message ?? body?.detail ?? JSON.stringify(error));
  };

  const start = async () => {
    setMessage('');
    try {
      const { data, error } = await api.POST('/api/virtual-plant/session', {
        body: { project, config },
      });
      if (data) setStatus(data);
      else fail(error);
    } catch {
      setMessage(OFFLINE);
    }
  };

  const control = async (action: 'run' | 'pause' | 'step' | 'reset' | 'stop') => {
    setMessage('');
    try {
      const { data, error } = await api.POST('/api/virtual-plant/control', {
        body: { action, speed: action === 'run' ? config.speed : null },
      });
      if (data) setStatus(data);
      else fail(error);
      if (action === 'stop') {
        setTags([]);
        setHistory(null);
      }
    } catch {
      setMessage(OFFLINE);
    }
  };

  const write = async (tag: Tag) => {
    const value = Number(drafts[tag.id]);
    if (!Number.isFinite(value)) {
      setMessage('Informe um número finito.');
      return;
    }
    try {
      const { error } = await api.POST('/api/virtual-plant/write', { body: { id: tag.id, value } });
      if (error) fail(error);
      else {
        setMessage('');
        void refresh();
      }
    } catch {
      setMessage(OFFLINE);
    }
  };

  const exportCsv = async (history_: boolean) => {
    try {
      const { data } = await api.GET('/api/virtual-plant/export.csv', {
        params: { query: { history: history_, tags: history_ ? trend : null } },
        parseAs: 'blob',
      });
      if (data === undefined) return;
      const link = document.createElement('a');
      link.href = URL.createObjectURL(data);
      link.download = history_ ? 'planta-virtual-tendencia.csv' : 'planta-virtual-tags.csv';
      link.click();
      URL.revokeObjectURL(link.href);
    } catch {
      setMessage(OFFLINE);
    }
  };

  const downloadConfig = () => {
    const blob = new Blob([JSON.stringify(config, null, 2)], { type: 'application/json' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'planta-virtual-config.json';
    link.click();
    URL.revokeObjectURL(link.href);
  };

  const loadConfig = async (file: File | undefined) => {
    if (!file) return;
    try {
      setConfig(parseConfig(await file.text()));
      setMessage('');
    } catch (error) {
      setMessage((error as Error).message);
    }
  };

  const groups = useMemo(() => [...new Set(tags.map((t) => t.group))].sort(), [tags]);
  const setSetting = (key: keyof Config['settings'], value: string) => {
    setConfig({ ...config, settings: { ...config.settings, [key]: Number(value) } });
  };
  const toggleTrend = (id: string) => {
    setTrend((current) =>
      current.includes(id)
        ? current.filter((t) => t !== id)
        : current.length < MAX_TREND
          ? [...current, id]
          : current,
    );
  };
  const num = (v: number | null | undefined) =>
    v === null || v === undefined ? '—' : Number(v.toPrecision(6)).toString();

  return (
    <div className="virtual-plant">
      <h2>Virtual Plant / Simulação Dinâmica</h2>
      <p role="note" className="vp-banner">
        <strong>PLANTA VIRTUAL / SIMULADO</strong> —{' '}
        {status?.warning ?? 'Não validado com dados industriais reais.'}
      </p>
      <p>
        {`Circuito aberto: ${project.name} (${String(project.units.length)} unidades).`} A simulação
        usa uma cópia isolada; o projeto e o solver estacionário permanecem intactos.
      </p>

      <fieldset disabled={active}>
        <legend>Configuração da sessão (hipóteses classe D)</legend>
        <div className="form">
          <label>
            Passo de integração (s)
            <input
              value={config.settings.step_s}
              onChange={(e) => {
                setSetting('step_s', e.target.value);
              }}
            />
          </label>
          <label>
            Constante de tempo do atuador (s)
            <input
              value={config.settings.actuator_tau_s}
              onChange={(e) => {
                setSetting('actuator_tau_s', e.target.value);
              }}
            />
          </label>
          <label>
            Constante de tempo do instrumento (s)
            <input
              value={config.settings.sensor_tau_s}
              onChange={(e) => {
                setSetting('sensor_tau_s', e.target.value);
              }}
            />
          </label>
          <label>
            Ruído do instrumento (relativo)
            <input
              value={config.settings.sensor_noise_relative}
              onChange={(e) => {
                setSetting('sensor_noise_relative', e.target.value);
              }}
            />
          </label>
          <label>
            Perturbação de alimentação (relativa)
            <input
              value={config.settings.disturbance_relative}
              onChange={(e) => {
                setSetting('disturbance_relative', e.target.value);
              }}
            />
          </label>
          <label>
            Semente
            <input
              value={config.settings.seed}
              onChange={(e) => {
                setSetting('seed', e.target.value);
              }}
            />
          </label>
          <label>
            Velocidade (0,1× a 10×)
            <input
              value={config.speed}
              onChange={(e) => {
                setConfig({ ...config, speed: Number(e.target.value) });
              }}
            />
          </label>
          <label>
            Porta OPC UA (loopback)
            <input
              value={config.ua_port}
              onChange={(e) => {
                setConfig({ ...config, ua_port: Number(e.target.value) });
              }}
            />
          </label>
          <label>
            <input
              type="checkbox"
              checked={config.ua}
              onChange={(e) => {
                setConfig({ ...config, ua: e.target.checked });
              }}
            />{' '}
            Servidor OPC UA
          </label>
          <label>
            <input
              type="checkbox"
              checked={config.da}
              onChange={(e) => {
                setConfig({ ...config, da: e.target.checked });
              }}
            />{' '}
            Servidor OPC DA (Windows)
          </label>
        </div>
        <div className="actions">
          <button type="button" onClick={downloadConfig}>
            <Download aria-hidden size={16} /> Salvar configuração
          </button>
          <label>
            Carregar configuração
            <input
              type="file"
              accept="application/json"
              onChange={(e) => void loadConfig(e.target.files?.[0])}
            />
          </label>
        </div>
      </fieldset>

      <div className="actions" role="group" aria-label="Controle da simulação">
        {!active && (
          <button type="button" onClick={() => void start()}>
            Iniciar
          </button>
        )}
        {active && (
          <>
            <button type="button" onClick={() => void control('run')} disabled={status?.running}>
              <Play aria-hidden size={16} /> Executar
            </button>
            <button type="button" onClick={() => void control('pause')} disabled={!status?.running}>
              <Pause aria-hidden size={16} /> Pausar
            </button>
            <button type="button" onClick={() => void control('step')} disabled={status?.running}>
              <SkipForward aria-hidden size={16} /> Avançar um passo
            </button>
            <button type="button" onClick={() => void control('reset')}>
              <RotateCcw aria-hidden size={16} /> Resetar
            </button>
            <button type="button" onClick={() => void control('stop')}>
              <Square aria-hidden size={16} /> Encerrar
            </button>
          </>
        )}
      </div>
      {message && <p role="alert">{message}</p>}

      {active && status && (
        <section aria-label="Estado da sessão">
          <ul className="vp-status">
            <li>Tempo simulado: {num(status.sim_time_s)} s</li>
            <li>Estado: {status.running ? 'em execução' : 'pausada'}</li>
            <li>Velocidade: {status.speed}×</li>
            <li>
              Overruns: {status.overruns} (máx. {num(status.max_step_ms)} ms/passo)
            </li>
            <li>OPC UA: {status.state.ua}</li>
            <li>OPC DA: {status.state.da}</li>
            {status.ua_endpoint && (
              <li>
                Endpoint UA: <code>{status.ua_endpoint}</code> — namespace{' '}
                <code>{status.ua_namespace}</code>
              </li>
            )}
            {status.da_progid && (
              <li>
                ProgID DA: <code>{status.da_progid}</code>
              </li>
            )}
            {status.error && <li role="alert">Falha do solver: {status.error}</li>}
          </ul>
          {status.solver_warnings.length > 0 && (
            <details>
              <summary>Avisos do solver ({status.solver_warnings.length})</summary>
              <ul>
                {status.solver_warnings.map((w) => (
                  <li key={w}>{w}</li>
                ))}
              </ul>
            </details>
          )}
        </section>
      )}

      {active && (
        <>
          <section aria-label="Tendência">
            <h3>Tendência</h3>
            <Trend history={history} tags={trend} />
            <ul className="vp-legend">
              {trend.map((id, k) => (
                <li key={id} style={{ color: COLORS[k % COLORS.length] }}>
                  {id}
                </li>
              ))}
            </ul>
          </section>
          <section aria-label="Tabela de tags">
            <h3>Tags ({tags.length})</h3>
            <div className="form">
              <label>
                Pesquisar
                <input
                  value={query}
                  onChange={(e) => {
                    setQuery(e.target.value);
                  }}
                />
              </label>
              <label>
                Grupo
                <select
                  value={group}
                  onChange={(e) => {
                    setGroup(e.target.value);
                  }}
                >
                  <option value="">Todos</option>
                  {groups.map((g) => (
                    <option key={g} value={g}>
                      {g}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <div className="actions">
              <button type="button" onClick={() => void exportCsv(false)}>
                <Download aria-hidden size={16} /> Exportar tags (CSV)
              </button>
              <button
                type="button"
                onClick={() => void exportCsv(true)}
                disabled={trend.length === 0}
              >
                <Download aria-hidden size={16} /> Exportar tendência (CSV)
              </button>
            </div>
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th>Tendência</th>
                    <th>Tag</th>
                    <th>Valor</th>
                    <th>Unid.</th>
                    <th>Qualidade</th>
                    <th>Limites</th>
                    <th>Acesso</th>
                    <th>NodeId UA</th>
                    <th>ItemID DA</th>
                    <th>Timestamp</th>
                    <th>Escrever</th>
                  </tr>
                </thead>
                <tbody>
                  {tags.map((tag) => (
                    <tr key={tag.id}>
                      <td>
                        <input
                          type="checkbox"
                          aria-label={`Tendência de ${tag.id}`}
                          checked={trend.includes(tag.id)}
                          onChange={() => {
                            toggleTrend(tag.id);
                          }}
                        />
                      </td>
                      <td title={tag.description}>{tag.id}</td>
                      <td>{num(tag.value)}</td>
                      <td>{tag.unit}</td>
                      <td>{tag.quality}</td>
                      <td>
                        {num(tag.low)} – {num(tag.high)}
                      </td>
                      <td>{tag.writable ? 'RW' : 'RO'}</td>
                      <td>
                        <code>{tag.ua_nodeid}</code>
                      </td>
                      <td>
                        <code>{tag.da_itemid}</code>
                      </td>
                      <td>{tag.timestamp}</td>
                      <td>
                        {tag.writable && (
                          <>
                            <input
                              aria-label={`Valor para ${tag.id}`}
                              value={drafts[tag.id] ?? ''}
                              onChange={(e) => {
                                setDrafts({ ...drafts, [tag.id]: e.target.value });
                              }}
                            />
                            <button type="button" onClick={() => void write(tag)}>
                              Aplicar
                            </button>
                          </>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
          <section aria-label="Auditoria de escritas">
            <h3>Últimas escritas (UI, UA e DA)</h3>
            <ul>
              {writes.map((w) => (
                <li key={`${w.timestamp}${w.tag}`}>
                  t={num(w.sim_time_s)} s — {w.tag} ← {num(w.value)} ({w.source})
                </li>
              ))}
            </ul>
          </section>
        </>
      )}
    </div>
  );
}
