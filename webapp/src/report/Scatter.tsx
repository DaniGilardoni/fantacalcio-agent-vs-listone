import type { Claim, Comparison } from '../types';
import { pct } from '../data';
import { Empty } from './Md';

const W = 1200;
const H = 500;
const M = { l: 64, r: 24, t: 24, b: 56 };

/** One chart, set large: every reported combination by cell size (log) and churn rate. The claimed ones carry the accent. */
export function Scatter({ comparison }: { comparison: Comparison | null }) {
  const pts = (comparison?.claims ?? []).filter((c): c is Claim & { n: number; churn_rate: number } => !!c.n && c.churn_rate !== null);
  if (!comparison || pts.length === 0) return <Empty>No combinations to plot yet.</Empty>;

  const minCell = comparison.min_cell_size;
  const baseline = comparison.analysis?.baseline_churn_rate ?? null;
  const lo = Math.log10(Math.min(minCell / 2, ...pts.map((p) => p.n)));
  const hi = Math.log10(Math.max(...pts.map((p) => p.n)) * 1.15);
  const yMax = Math.min(1, Math.ceil((Math.max(...pts.map((p) => p.churn_rate)) + 0.05) * 10) / 10);
  const x = (n: number) => M.l + ((Math.log10(n) - lo) / (hi - lo)) * (W - M.l - M.r);
  const y = (v: number) => H - M.b - (v / yMax) * (H - M.t - M.b);
  const xTicks = [10, 30, 100, 300, 1000, 3000, 10000].filter((t) => Math.log10(t) >= lo && Math.log10(t) <= hi);
  const yTicks = Array.from({ length: Math.round(yMax * 10) + 1 }, (_, i) => i / 10);
  const labelled = pts.filter((p) => p.source === 'agent' || p.claimed_significant);

  return (
    <figure className="chart">
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Scatter chart of reported combinations: customers in the cell against churn rate">
        {yTicks.map((t) => (
          <g key={t}>
            <line className="chart__grid" x1={M.l} x2={W - M.r} y1={y(t)} y2={y(t)} />
            <text className="chart__tick" x={M.l - 10} y={y(t) + 4} textAnchor="end">{pct(t, 0)}</text>
          </g>
        ))}
        {xTicks.map((t) => (
          <text key={t} className="chart__tick" x={x(t)} y={H - M.b + 22} textAnchor="middle">{t.toLocaleString('en-GB')}</text>
        ))}
        <text className="chart__axis" x={(M.l + W - M.r) / 2} y={H - 8} textAnchor="middle">customers in the combination (log scale)</text>
        <line className="chart__limit" x1={x(minCell)} x2={x(minCell)} y1={M.t} y2={H - M.b} />
        <text className="chart__note" x={x(minCell) + 8} y={M.t + 14}>under {minCell}: not tested</text>
        {baseline !== null && (
          <g>
            <line className="chart__base" x1={M.l} x2={W - M.r} y1={y(baseline)} y2={y(baseline)} />
            <text className="chart__note" x={W - M.r} y={y(baseline) - 8} textAnchor="end">baseline {pct(baseline)}</text>
          </g>
        )}
        {pts.filter((p) => p.source === 'analysis').map((p) => (
          <circle key={`a-${p.combination_key}`} className={p.claimed_significant ? 'mark mark--claimed' : 'mark mark--mine'} cx={x(p.n)} cy={y(p.churn_rate)} r={p.claimed_significant ? 7 : 4} />
        ))}
        {pts.filter((p) => p.source === 'agent').map((p) => (
          <rect key={`g-${p.run_id}-${p.combination_key}`} className={p.claimed_significant ? 'mark mark--agent-claimed' : 'mark mark--agent'} x={x(p.n) - 6} y={y(p.churn_rate) - 6} width={12} height={12} />
        ))}
        {labelled.map((p, i) => (
          <text key={`l-${p.source}-${p.run_id}-${p.combination_key}`} className="chart__label" x={x(p.n)} y={y(p.churn_rate) - 12} textAnchor="middle">
            {i + 1}
          </text>
        ))}
      </svg>
      <ol className="chart__key">
        {labelled.map((p, i) => (
          <li key={`k-${p.source}-${p.run_id}-${p.combination_key}`} value={i + 1}>
            {p.combination}: {p.source === 'agent' ? 'agent' : 'mine'}, n <span className="num">{p.n.toLocaleString('en-GB')}</span>, churn <span className="num">{pct(p.churn_rate)}</span>
            {p.claimed_significant ? ', claimed' : ''}
          </li>
        ))}
      </ol>
      <figcaption className="chart__legend">
        <span><svg width="14" height="14" aria-hidden="true"><circle className="mark mark--claimed" cx="7" cy="7" r="6" /></svg>Mine, claimed</span>
        <span><svg width="14" height="14" aria-hidden="true"><circle className="mark mark--mine" cx="7" cy="7" r="4" /></svg>Mine, above baseline only</span>
        <span><svg width="14" height="14" aria-hidden="true"><rect className="mark mark--agent" x="1" y="1" width="12" height="12" /></svg>Agent, reported</span>
      </figcaption>
    </figure>
  );
}
