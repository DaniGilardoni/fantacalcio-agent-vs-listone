import type { Cell } from '../types';
import { fmt, signed } from '../data';
import { ROLES, ROLE_NAME, TIERS, TIER_NAME } from './roles';
import { useTip } from './Tip';

const W = 720;
const ROW = 30;
const GAP = 14;
const M = { l: 150, r: 24, t: 16, b: 44 };

/** Mean residual (points above or below the price's prediction) for the 12 role × price-tier cells, with 95% CIs. */
export function CellsChart({ cells }: { cells: Cell[] }) {
  const { bind, node } = useTip();
  const ordered = ROLES.flatMap((r) => TIERS.map((t) => cells.find((c) => c.role === r && c.price_tier === t)).filter((c): c is Cell => !!c));
  const lim = Math.ceil(Math.max(...ordered.map((c) => Math.max(Math.abs(c.ci_low ?? 0), Math.abs(c.ci_high ?? 0)))) / 10) * 10;
  const H = M.t + M.b + ordered.length * ROW + (ROLES.length - 1) * GAP;
  const x = (v: number) => M.l + ((v + lim) / (2 * lim)) * (W - M.l - M.r);
  const yOf = (i: number) => M.t + i * ROW + Math.floor(i / 3) * GAP + ROW / 2;
  const ticks = Array.from({ length: (2 * lim) / 10 + 1 }, (_, i) => -lim + i * 10);

  return (
    <figure className="chart">
      <div className="chart__scroll" role="region" aria-label="Chart, scrolls sideways on small screens" tabIndex={0}>
      <div className="chart__box">
        <svg viewBox={`0 0 ${W} ${H}`} role="group" aria-label="Mean residual per role and price tier, with 95% confidence intervals">
          {ticks.map((t) => (
            <g key={t}>
              <line className={t === 0 ? 'zero' : 'grid'} x1={x(t)} x2={x(t)} y1={M.t - 6} y2={H - M.b + 4} />
              <text className="axis" x={x(t)} y={H - M.b + 22} textAnchor="middle">{t > 0 ? `+${t}` : t}</text>
            </g>
          ))}
          <text className="axis axis--title" x={x(0)} y={H - 6} textAnchor="middle">fantasy points per season vs the price's prediction</text>
          {ordered.map((c, i) => {
            const cy = yOf(i);
            const label = `${ROLE_NAME[c.role]}, ${TIER_NAME[c.price_tier]}`;
            return (
              <g key={`${c.role}-${c.price_tier}`}>
                {i % 3 === 0 && (
                  <g>
                    <rect className={`rolechip rolechip--${c.role}`} x={8} y={cy - 11} width={22} height={22} rx={4} />
                    <text className="rolechip__t" x={19} y={cy + 1} textAnchor="middle" dominantBaseline="middle">{c.role}</text>
                  </g>
                )}
                <text className="axis axis--row" x={M.l - 12} y={cy} textAnchor="end" dominantBaseline="middle">{TIER_NAME[c.price_tier]}</text>
                <line className={`ci ci--${c.role}`} x1={x(c.ci_low ?? c.mean_residual)} x2={x(c.ci_high ?? c.mean_residual)} y1={cy} y2={cy} />
                <circle className={`mark mark--${c.role}`} cx={x(c.mean_residual)} cy={cy} r={6.5} />
                <rect
                  className="hit"
                  x={M.l}
                  y={cy - ROW / 2}
                  width={W - M.l - M.r}
                  height={ROW}
                  {...bind(
                    (x(c.mean_residual) / W) * 100,
                    (cy / H) * 100,
                    <>
                      <strong>{label}</strong>
                      <span>{signed(c.mean_residual)} points (95% CI {signed(c.ci_low ?? NaN)} to {signed(c.ci_high ?? NaN)})</span>
                      <span>q = {fmt(c.q_value, 2)} · {c.n} player-seasons</span>
                      {c.points_per_credit !== null && <span>{fmt(c.points_per_credit, 1)} points per credit</span>}
                    </>,
                    `${label}: ${signed(c.mean_residual)} points, q ${fmt(c.q_value, 2)}, ${c.n} player-seasons`,
                  )}
                />
              </g>
            );
          })}
        </svg>
        {node}
      </div>
      </div>
      <figcaption>Right of zero: scored more than the price predicts. Intervals are uncorrected; after correcting for 12 comparisons none is significant (smallest q = {fmt(Math.min(...ordered.map((c) => c.q_value ?? 1)), 2)}).</figcaption>
    </figure>
  );
}
