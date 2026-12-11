import { useState } from 'react';
import { ConvergenceChart } from './ConvergenceChart';
import {
  circulatingLoads,
  format,
  rmsDeviation,
  type SimulationResult,
  type StreamResult,
  streamName,
} from './model';
import { PsdChart, type Scenario } from './PsdChart';
import { fromUm, type SizeUnit } from './size';

type Column = [string, (s: StreamResult) => string];

const BASE_COLUMNS: Column[] = [
  ['Sólidos (t/h)', (s) => format(s.solids_tph)],
  ['Água (t/h)', (s) => format(s.water_tph)],
  ['% sólidos', (s) => format(s.solids_percent, 1)],
  ['Densidade da polpa (t/m³)', (s) => format(s.pulp_density_t_m3, 3)],
];

/** Teor de cada espécie nos sólidos; só aparece quando há mais de uma. */
const gradeColumns = (species: string[]): Column[] =>
  species.length < 2
    ? []
    : species.map((name, i) => [
        `${name} (%)`,
        (s) =>
          format(
            s.solids_tph > 0 ? (100 * (s.solids_by_species_tph[i] ?? 0)) / s.solids_tph : null,
            2,
          ),
      ]);

const FE_COLUMN: Column = ['Fe (%)', (s) => format(s.fe_percent, 2)];
const SIO2_COLUMN: Column = ['SiO₂ (%)', (s) => format(s.sio2_percent, 2)];
const FE_RECOVERY_COLUMN: Column = ['Recuperação Fe (%)', (s) => format(s.fe_recovery_percent, 1)];

const p80Column = (unit: SizeUnit, apertures: number[]): Column => [
  `P80 (${unit})`,
  (s) => {
    if (typeof s.p80_um === 'number') {
      return format(fromUm(s.p80_um, unit), unit === 'cm' ? 2 : 1);
    }
    // Fora das peneiras não se estima: mostra de que lado ficou.
    const finest = s.passing_percent?.at(-1);
    if (finest !== undefined && finest > 80)
      return `< ${format(fromUm(apertures.at(-1) ?? 0, unit), unit === 'cm' ? 2 : 0)}`;
    const coarsest = s.passing_percent?.[0];
    if (coarsest !== undefined && coarsest < 80)
      return `> ${format(fromUm(apertures[0] ?? 0, unit), unit === 'cm' ? 2 : 0)}`;
    return '—';
  },
];

export function Results({
  unit,
  species,
  result,
  apertures,
  stale,
  measured,
  scenarios,
  onKeep,
  onClear,
}: {
  result: SimulationResult;
  apertures: number[];
  stale: boolean;
  unit: SizeUnit;
  species: string[];
  measured: Record<string, number[]>;
  scenarios: Scenario[];
  onKeep: () => void;
  onClear: () => void;
}) {
  const [copied, setCopied] = useState('');
  const [curveOverrides, setCurveOverrides] = useState<Record<string, boolean>>({});
  const allStreams = [...result.feeds, ...result.streams];
  const clList = circulatingLoads(result);
  const selectableCurves = [
    ...result.feeds
      .filter((s) => s.passing_percent)
      .map((s) => ({
        key: `feed:${streamName(s)}`,
        label: `alimentação → ${streamName(s)}`,
        stream: s,
        defaultOn: true,
      })),
    ...result.streams
      .filter((s) => s.passing_percent)
      .map((s) => ({
        key: `stream:${streamName(s)}`,
        label: `${streamName(s)}${s.is_product ? ' (produto)' : ''}`,
        stream: s,
        defaultOn: Boolean(s.is_product || measured[streamName(s)]),
      })),
  ];
  const visibleStreams = selectableCurves
    .filter((c) => curveOverrides[c.key] ?? c.defaultOn)
    .map((c) => c.stream);
  const chemistryColumns: Column[] = [
    ...(allStreams.some((s) => typeof s.fe_percent === 'number') ? [FE_COLUMN] : []),
    ...(allStreams.some((s) => typeof s.sio2_percent === 'number') ? [SIO2_COLUMN] : []),
    ...(result.streams.some((s) => typeof s.fe_recovery_percent === 'number')
      ? [FE_RECOVERY_COLUMN]
      : []),
  ];
  const COLUMNS = [
    ...BASE_COLUMNS,
    p80Column(unit, apertures),
    ...gradeColumns(species),
    ...chemistryColumns,
  ];
  const rows = [
    ...result.feeds.map((s) => ({ s, label: `alimentação → ${streamName(s)}` })),
    ...result.streams.map((s) => ({
      s,
      label: `${streamName(s)}${s.is_product ? ' (produto)' : ''}`,
    })),
  ];
  const copy = () => {
    const table = [
      ['Corrente', ...COLUMNS.map(([title]) => title)],
      ...rows.map(({ s, label }) => [label, ...COLUMNS.map(([, value]) => value(s))]),
    ];
    navigator.clipboard
      .writeText(table.map((line) => line.join('\t')).join('\n'))
      .then(() => {
        setCopied('Tabela copiada.');
      })
      .catch(() => {
        setCopied('O navegador não permitiu copiar.');
      });
  };

  return (
    <>
      {stale && <p className="warning">Resultados desatualizados: simule novamente.</p>}
      <p>
        {result.iterations > 0
          ? `Reciclo convergido em ${String(result.iterations)} iterações.`
          : 'Circuito aberto.'}{' '}
        Erro de balanço global: {result.global_residual_tph.toExponential(1)} t/h.{' '}
        {clList.map((cl) => (
          <span key={cl.unit}>
            Carga circulante ({cl.unit}): <strong>{format(cl.percent, 1)}%</strong>.{' '}
          </span>
        ))}
        <strong className="warning">Modelo não calibrado nem validado em planta.</strong>
      </p>
      {result.warnings.map((message) => (
        <p key={message} className="warning">
          {message}
        </p>
      ))}
      {result.example_units.length > 0 && (
        <p className="warning">Ainda com valores de exemplo: {result.example_units.join(', ')}.</p>
      )}
      <button type="button" onClick={copy}>
        Copiar tabela
      </button>{' '}
      <button type="button" onClick={onKeep} disabled={stale}>
        Guardar cenário
      </button>{' '}
      {scenarios.length > 0 && (
        <button type="button" onClick={onClear}>
          Limpar cenários
        </button>
      )}
      <span role="status">{copied}</span>
      <div className="results-body">
        <table>
          <thead>
            <tr>
              <th scope="col">Corrente</th>
              {COLUMNS.map(([title]) => (
                <th key={title} scope="col">
                  {title}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(({ s, label }) => (
              <tr key={label}>
                <th scope="row">{label}</th>
                {COLUMNS.map(([title, value]) => (
                  <td key={title}>{value(s)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
        <div>
          {selectableCurves.length > 0 && (
            <div className="psd-selector" role="group" aria-label="Correntes no gráfico PSD">
              {selectableCurves.map((c) => {
                const checked = curveOverrides[c.key] ?? c.defaultOn;
                return (
                  <label key={c.key}>
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={(event) => {
                        setCurveOverrides((prev) => ({ ...prev, [c.key]: event.target.checked }));
                      }}
                    />
                    {c.label}
                  </label>
                );
              })}
            </div>
          )}
          <PsdChart
            apertures={apertures.map((a) => fromUm(a, unit))}
            unit={unit}
            streams={visibleStreams}
            measured={measured}
            scenarios={scenarios}
          />
        </div>
      </div>
      <table>
        <caption>Equipamentos: indicadores e erro de balanço</caption>
        <tbody>
          {Object.entries(result.unit_residual_tph).flatMap(([unit, residual]) =>
            [
              ...Object.entries(result.unit_indicators[unit] ?? {}).map(
                ([label, value]) => [label, format(value, 1)] as const,
              ),
              ['Erro de balanço (t/h)', residual.toExponential(1)] as const,
            ].map(([label, value]) => (
              <tr key={`${unit} ${label}`}>
                <th scope="row">{`${unit} · ${label}`}</th>
                <td>{value}</td>
              </tr>
            )),
          )}
        </tbody>
      </table>
      {result.residual_history.length > 0 && (
        <details>
          <summary>
            Convergência do reciclo ({String(result.iterations)} iterações, resíduo final{' '}
            {result.global_residual_tph.toExponential(1)} t/h)
          </summary>
          <ConvergenceChart history={result.residual_history} />
        </details>
      )}
      {Object.keys(measured).length > 0 && (
        <table>
          <caption>Medido × simulado</caption>
          <thead>
            <tr>
              <th scope="col">Corrente</th>
              <th scope="col">Desvio RMS da granulometria (pontos %)</th>
            </tr>
          </thead>
          <tbody>
            {result.streams
              .filter((s) => measured[streamName(s)])
              .map((s) => (
                <tr key={streamName(s)}>
                  <th scope="row">{streamName(s)}</th>
                  <td>
                    {format(
                      rmsDeviation(measured[streamName(s)] ?? [], s.passing_percent ?? []),
                      2,
                    )}
                  </td>
                </tr>
              ))}
          </tbody>
        </table>
      )}
      {scenarios.length > 0 && (
        <table>
          <caption>Produtos por cenário</caption>
          <thead>
            <tr>
              <th scope="col">Cenário · corrente</th>
              {COLUMNS.map(([title]) => (
                <th key={title} scope="col">
                  {title}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {[...scenarios, { name: 'atual', streams: result.streams }].flatMap((scenario) =>
              scenario.streams
                .filter((s) => s.is_product)
                .map((s) => (
                  <tr key={`${scenario.name} ${streamName(s)}`}>
                    <th scope="row">{`${scenario.name} · ${streamName(s)}`}</th>
                    {COLUMNS.map(([title, value]) => (
                      <td key={title}>{value(s)}</td>
                    ))}
                  </tr>
                )),
            )}
          </tbody>
        </table>
      )}
    </>
  );
}
