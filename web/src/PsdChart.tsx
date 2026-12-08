import { logTicks } from './scale';
import { format, type StreamResult, streamName } from './model';

const W = 640;
const H = 300;
const M = { left: 48, right: 12, top: 12, bottom: 40 };
const COLORS = ['#4c9be0', '#f0a35e', '#6fcf97', '#d58cd6', '#e5d15b', '#ff7b7b', '#8fd3d9'];

export type Scenario = { name: string; streams: StreamResult[] };

export function PsdChart({
  unit,
  apertures,
  streams,
  measured,
  scenarios,
}: {
  apertures: number[];
  unit: string;
  streams: StreamResult[];
  measured: Record<string, number[]>;
  scenarios: Scenario[];
}) {
  const min = Math.min(...apertures);
  const max = Math.max(...apertures);
  const x = (um: number) =>
    M.left + (Math.log(um / min) / Math.log(max / min)) * (W - M.left - M.right);
  const y = (percent: number) => M.top + (1 - percent / 100) * (H - M.top - M.bottom);
  const curves = streams.filter((s) => s.passing_percent);

  return (
    <figure>
      <svg viewBox={`0 0 ${String(W)} ${String(H)}`} role="img" aria-label="Curvas granulométricas">
        {[0, 20, 40, 60, 80, 100].map((p) => (
          <g key={p}>
            <line
              x1={M.left}
              x2={W - M.right}
              y1={y(p)}
              y2={y(p)}
              className={p === 80 ? 'grid p80' : 'grid'}
            />
            <text x={M.left - 6} y={y(p) + 4} textAnchor="end">
              {p}
            </text>
          </g>
        ))}
        {logTicks(min, max).map((t) => (
          <g key={t}>
            <line x1={x(t)} x2={x(t)} y1={M.top} y2={H - M.bottom} className="grid" />
            <text x={x(t)} y={H - M.bottom + 16} textAnchor="middle">
              {t}
            </text>
          </g>
        ))}
        <text x={(W + M.left) / 2} y={H - 4} textAnchor="middle">
          Abertura ({unit}, escala log)
        </text>
        <text transform={`translate(12 ${String(H / 2)}) rotate(-90)`} textAnchor="middle">
          Passante acumulado (%)
        </text>
        {scenarios.flatMap((scenario) =>
          curves.map((s, i) => {
            const old = scenario.streams.find((o) => streamName(o) === streamName(s));
            if (old?.passing_percent?.length !== apertures.length) return null;
            return (
              <polyline
                key={`${scenario.name} ${streamName(s)}`}
                points={apertures
                  .map((a, k) => `${String(x(a))},${String(y(old.passing_percent?.[k] ?? 0))}`)
                  .join(' ')}
                fill="none"
                stroke={COLORS[i % COLORS.length]}
                strokeDasharray="6 4"
                opacity={0.6}
              >
                <title>{`${scenario.name}: ${streamName(s)}`}</title>
              </polyline>
            );
          }),
        )}
        {curves.map((s, i) =>
          measured[streamName(s)]?.map((value, k) => (
            <rect
              key={`${streamName(s)} ${String(k)}`}
              x={x(apertures[k] ?? min) - 4}
              y={y(value) - 4}
              width={8}
              height={8}
              fill="none"
              stroke={COLORS[i % COLORS.length]}
              strokeWidth={2}
            >
              <title>{`medido em ${streamName(s)}: ${format(value, 1)}%`}</title>
            </rect>
          )),
        )}
        {curves.map((s, i) => {
          const points = apertures.map((a, k) => ({
            a,
            px: x(a),
            py: y(s.passing_percent?.[k] ?? 0),
            percent: s.passing_percent?.[k],
          }));
          const color = COLORS[i % COLORS.length];
          return (
            <g key={streamName(s)} stroke={color} fill={color}>
              <polyline
                points={points.map((p) => `${String(p.px)},${String(p.py)}`).join(' ')}
                fill="none"
              />
              {points.map((p) => (
                <circle key={p.a} cx={p.px} cy={p.py} r={3}>
                  <title>{`${streamName(s)}: ${format(p.percent, 1)}% < ${String(p.a)} ${unit}`}</title>
                </circle>
              ))}
            </g>
          );
        })}
      </svg>
      <figcaption>
        {curves.map((s, i) => (
          <span key={streamName(s)}>
            <i style={{ background: COLORS[i % COLORS.length] }} />
            {streamName(s)}
          </span>
        ))}
        <small>Quadrados: medido. Tracejado: cenários guardados.</small>
      </figcaption>
    </figure>
  );
}
