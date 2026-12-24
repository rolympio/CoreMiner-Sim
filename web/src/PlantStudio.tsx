import { Copy, Download } from 'lucide-react';
import { useState } from 'react';
import { api } from './api/client';
import type { components } from './api/schema';
import { format, type Project } from './model';

type PlantStudy = components['schemas']['PlantStudy'];
type PlantRequest = components['schemas']['PlantStudyRequest'];

const OFFLINE = 'Núcleo indisponível. Inicie a API e tente de novo.';
const POSITIVE = 'Informe um número maior que zero.';

const TARIFF_FIELDS = [
  ['energy_peak_per_kwh', 'Energia na ponta (moeda/kWh)'],
  ['energy_offpeak_per_kwh', 'Energia fora de ponta (moeda/kWh)'],
  ['demand_peak_per_kw_month', 'Demanda na ponta (moeda/kW·mês)'],
  ['demand_offpeak_per_kw_month', 'Demanda fora de ponta (moeda/kW·mês)'],
  ['peak_share_of_energy', 'Fração dos kWh na ponta (0–1)'],
  ['tax_rate', 'Tributos por dentro (0 a menos de 1)'],
  ['source', 'Fonte da tarifa'],
  ['base_date', 'Data-base (AAAA-MM)'],
] as const;
type TariffKey = (typeof TARIFF_FIELDS)[number][0];
const TEXT_FIELDS = new Set<TariffKey>(['source', 'base_date']);

/** Estudo conceitual de planta sobre o circuito aberto: energia, CAPEX e OPEX de energia. */
export function PlantStudio({ project }: { project: Project }) {
  const [tph, setTph] = useState('500');
  const [hours, setHours] = useState('7000');
  const [efficiency, setEfficiency] = useState('0.95');
  const [currency, setCurrency] = useState('BRL');
  const [study, setStudy] = useState<PlantStudy | null>(null);
  const [extra, setExtra] = useState('');
  const [tariff, setTariff] = useState<Record<TariffKey, string>>({
    energy_peak_per_kwh: '',
    energy_offpeak_per_kwh: '',
    demand_peak_per_kw_month: '',
    demand_offpeak_per_kw_month: '',
    peak_share_of_energy: '',
    tax_rate: '',
    source: '',
    base_date: '',
  });
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);

  const body = (): PlantRequest | null => {
    const nominal = Number(tph);
    const effective = Number(hours);
    const eta = Number(efficiency);
    if (!(nominal > 0) || !(effective > 0) || !(eta > 0 && eta <= 1) || currency.length !== 3) {
      setMessage(`${POSITIVE} Eficiência entre 0 e 1; moeda com 3 letras.`);
      return null;
    }
    let more: Record<string, unknown> = {};
    if (extra.trim()) {
      try {
        const parsed: unknown = JSON.parse(extra);
        if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed))
          throw new Error();
        more = parsed as Record<string, unknown>;
      } catch {
        setMessage('Campos adicionais: informe um objeto JSON válido.');
        return null;
      }
    }
    const filled = TARIFF_FIELDS.filter(([key]) => tariff[key].trim() !== '');
    if (filled.length > 0 && filled.length < TARIFF_FIELDS.length) {
      setMessage('Tarifa: preencha todos os campos ou nenhum.');
      return null;
    }
    const tariffBody =
      filled.length === 0
        ? {}
        : {
            tariff: {
              currency: currency.toUpperCase(),
              ...Object.fromEntries(
                TARIFF_FIELDS.map(([key]) => [
                  key,
                  TEXT_FIELDS.has(key) ? tariff[key].trim() : Number(tariff[key]),
                ]),
              ),
            },
          };
    return {
      ...more,
      ...tariffBody,
      project,
      criteria: {
        nominal_tph: { value: nominal, origin: 'D' },
        effective_hours_per_year: effective,
      },
      drive_efficiency: eta,
      currency: currency.toUpperCase(),
    } as PlantRequest;
  };

  const run = async () => {
    const request = body();
    if (!request) return;
    setBusy(true);
    setMessage('');
    try {
      const { data, error } = await api.POST('/api/plant/study', { body: request });
      if (data) setStudy(data as PlantStudy);
      else setMessage(JSON.stringify(error));
    } catch {
      setMessage(OFFLINE);
    } finally {
      setBusy(false);
    }
  };

  const download = async () => {
    const request = body();
    if (!request) return;
    try {
      const { data, error } = await api.POST('/api/plant/study/xlsx', {
        body: request,
        parseAs: 'blob',
      });
      if (!data) {
        setMessage(JSON.stringify(error));
        return;
      }
      const link = document.createElement('a');
      link.href = URL.createObjectURL(data);
      link.download = 'estudo-planta.xlsx';
      link.click();
      URL.revokeObjectURL(link.href);
    } catch {
      setMessage(OFFLINE);
    }
  };

  const copyPrompt = async () => {
    try {
      const { data } = await api.GET('/api/plant/prompt', {
        params: { query: { fmt: 'txt' } },
        parseAs: 'text',
      });
      if (!data) {
        setMessage(OFFLINE);
        return;
      }
      await navigator.clipboard.writeText(data);
      setMessage('Prompt da aba 39 copiado.');
    } catch {
      setMessage(OFFLINE);
    }
  };

  return (
    <div className="plant-studio">
      <h2>Estudo de planta (conceitual)</h2>
      <p>
        Estimativa de engenharia, não orçamento. Nenhum preço, tarifa ou salário é embutido: os
        valores vêm de você. Itens sem preço aparecem como &ldquo;necessitam cotação&rdquo;.
      </p>
      <div className="form">
        <label>
          Vazão nominal (t/h)
          <input
            value={tph}
            onChange={(e) => {
              setTph(e.target.value);
            }}
          />
        </label>
        <label>
          Horas efetivas por ano
          <input
            value={hours}
            onChange={(e) => {
              setHours(e.target.value);
            }}
          />
        </label>
        <label>
          Eficiência do acionamento (0–1)
          <input
            value={efficiency}
            onChange={(e) => {
              setEfficiency(e.target.value);
            }}
          />
        </label>
        <label>
          Moeda
          <input
            value={currency}
            onChange={(e) => {
              setCurrency(e.target.value);
            }}
          />
        </label>
      </div>
      <fieldset>
        <legend>Tarifa de energia (opcional; prevalece sobre o JSON)</legend>
        {TARIFF_FIELDS.map(([key, label]) => (
          <label key={key}>
            {label}
            <input
              value={tariff[key]}
              onChange={(e) => {
                setTariff({ ...tariff, [key]: e.target.value });
              }}
            />
          </label>
        ))}
      </fieldset>
      <label>
        Campos adicionais (JSON): prices, tariff, personnel, opex_items, capex_adders,
        capex_uncertainty, bond_wi_kwh_t, installation_factor
        <textarea
          rows={6}
          value={extra}
          onChange={(e) => {
            setExtra(e.target.value);
          }}
        />
      </label>
      <div className="actions">
        <button type="button" disabled={busy} onClick={() => void run()}>
          Calcular
        </button>
        <button type="button" onClick={() => void download()}>
          <Download aria-hidden size={16} /> Baixar planilha (.xlsx)
        </button>
        <button type="button" onClick={() => void copyPrompt()}>
          <Copy aria-hidden size={16} /> Copiar prompt (aba 39)
        </button>
      </div>
      {message && <p role="alert">{message}</p>}
      {study && (
        <section aria-label="Resultado do estudo">
          <dl>
            <dt>Energia anual</dt>
            <dd>{format(study.energy.annual_kwh / 1e6, 2)} GWh/ano</dd>
            <dt>Energia específica</dt>
            <dd>{format(study.energy.kwh_per_t_feed, 2)} kWh/t</dd>
            <dt>Demanda simultânea</dt>
            <dd>{format(study.energy.simultaneous_demand_kw, 0)} kW</dd>
            <dt>CAPEX de equipamentos</dt>
            <dd>
              {format(study.capex_total, 0)} {study.request.currency}
            </dd>
          </dl>
          {study.missing_power.length > 0 && (
            <p>Sem potência publicada: {study.missing_power.join(', ')}</p>
          )}
          {study.missing_prices.length > 0 && (
            <p>Necessitam cotação: {study.missing_prices.join(', ')}</p>
          )}
          <ul>
            {study.notes.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
