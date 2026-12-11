const W = 560;
const H = 200;
const M = { left: 56, right: 16, top: 14, bottom: 36 };
const FLOOR = 1e-15;

export function ConvergenceChart({ history }: { history: number[] }) {
  if (history.length === 0) return null;
  const clamped = history.map((v) => Math.max(v, FLOOR));
  const logs = clamped.map((v) => Math.log10(v));
  const minExp = Math.floor(Math.min(...logs));
  const maxExp = Math.max(minExp + 1, Math.ceil(Math.max(...logs)));
  const span = Math.max(1, history.length - 1);

  const x = (index: number) => M.left + (index / span) * (W - M.left - M.right);
  const y = (exp: number) => M.top + ((maxExp - exp) / (maxExp - minExp)) * (H - M.top - M.bottom);

  const step = Math.max(1, Math.ceil((maxExp - minExp) / 6));
  const ticks: number[] = [];
  for (let e = minExp; e <= maxExp; e += step) ticks.push(e);

  const points = logs.map((e, i) => ({
    iter: i + 1,
    raw: history[i] ?? 0,
    px: history.length === 1 ? (W + M.left - M.right) / 2 : x(i),
    py: y(e),
  }));

  return (
    <figure>
      <svg
        viewBox={`0 0 ${String(W)} ${String(H)}`}
        role="img"
        aria-label="Histórico de convergência do reciclo"
      >
        {ticks.map((e) => (
          <g key={e}>
            <line x1={M.left} x2={W - M.right} y1={y(e)} y2={y(e)} className="grid" />
            <text x={M.left - 6} y={y(e) + 4} textAnchor="end">
              {`1e${String(e)}`}
            </text>
          </g>
        ))}
        <text x={(W + M.left) / 2} y={H - 4} textAnchor="middle">
          Iteração (Wegstein)
        </text>
        <text transform={`translate(14 ${String(H / 2)}) rotate(-90)`} textAnchor="middle">
          Resíduo (t/h, log)
        </text>
        <polyline
          points={points.map((p) => `${String(p.px)},${String(p.py)}`).join(' ')}
          fill="none"
          stroke="#4c9be0"
          strokeWidth={2}
        />
        {points.map((p) => (
          <circle key={p.iter} cx={p.px} cy={p.py} r={3} fill="#4c9be0">
            <title>{`Iteração ${String(p.iter)}: ${p.raw.toExponential(2)} t/h`}</title>
          </circle>
        ))}
      </svg>
    </figure>
  );
}
