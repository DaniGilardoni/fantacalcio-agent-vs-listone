import type { AuctionByRole, Role } from '../types';
import { int, seasonLabel, signed } from '../data';
import { ROLES, ROLE_NAME } from './roles';
import { useTip } from './Tip';

const W = 720;
const ROW = 64;
const M = { l: 150, r: 90, t: 12, b: 36 };

/** Real points of the agent and listone squads by role, summed over the three seasons, with the per-season gaps. */
export function RoleChart({ rows }: { rows: AuctionByRole[] }) {
  const { bind, node } = useTip();
  const seasons = Array.from(new Set(rows.map((r) => r.season))).sort();
  const sum = (role: Role, k: 'agent' | 'listone', f: 'real_points' | 'cost') => rows.filter((r) => r.role === role && r.strategy === k).reduce((a, r) => a + r[f], 0);
  const per = (role: Role, s: string, k: 'agent' | 'listone') => rows.find((r) => r.role === role && r.season === s && r.strategy === k)?.real_points ?? 0;
  const top = Math.ceil(Math.max(...ROLES.flatMap((r) => [sum(r, 'agent', 'real_points'), sum(r, 'listone', 'real_points')])) / 1000) * 1000;
  const H = M.t + ROLES.length * ROW + M.b;
  const x = (v: number) => M.l + (v / top) * (W - M.l - M.r);
  const ticks = Array.from({ length: top / 1000 + 1 }, (_, i) => i * 1000);

  return (
    <figure className="chart">
      <div className="legend" aria-hidden="true">
        <span className="legend__item"><i className="dot dot--b" />Agent</span>
        <span className="legend__item"><i className="dot dot--a" /><em>Listone</em></span>
      </div>
      <div className="chart__scroll" role="region" aria-label="Chart, scrolls sideways on small screens" tabIndex={0}>
        <div className="chart__box">
          <svg viewBox={`0 0 ${W} ${H}`} role="group" aria-label="Real points by role, three seasons summed">
            {ticks.map((t) => (
              <g key={t}>
                <line className="grid" x1={x(t)} x2={x(t)} y1={M.t} y2={H - M.b} />
                <text className="axis" x={x(t)} y={H - M.b + 20} textAnchor="middle">{int(t)}</text>
              </g>
            ))}
            {ROLES.map((role, i) => {
              const y0 = M.t + i * ROW;
              const a = sum(role, 'agent', 'real_points');
              const l = sum(role, 'listone', 'real_points');
              const gaps = seasons.map((s) => per(role, s, 'agent') - per(role, s, 'listone'));
              return (
                <g key={role}>
                  <rect className={`rolechip--${role}`} x={8} y={y0 + 14} width={28} height={28} rx={6} />
                  <text className="rolechip__t" x={22} y={y0 + 29} textAnchor="middle" dominantBaseline="middle">{role}</text>
                  <text className="axis axis--row" x={44} y={y0 + 29} dominantBaseline="middle">{ROLE_NAME[role]}</text>
                  <rect className="bar bar--b" x={M.l} y={y0 + 10} width={x(a) - M.l} height={18} rx={3} />
                  <rect className="bar bar--a" x={M.l} y={y0 + 31} width={x(l) - M.l} height={18} rx={3} />
                  <text className={`label ${a - l >= 0 ? 'label--up' : 'label--down'}`} x={W - M.r + 10} y={y0 + 30} dominantBaseline="middle">{signed(a - l, 0)}</text>
                  <rect
                    className="hit"
                    x={0}
                    y={y0}
                    width={W}
                    height={ROW}
                    {...bind(
                      (x(Math.max(a, l)) / W) * 100,
                      ((y0 + 8) / H) * 100,
                      <>
                        <strong>{ROLE_NAME[role]}, three seasons</strong>
                        <span>Agent: {int(a)} points for {int(sum(role, 'agent', 'cost'))} credits</span>
                        <span><em>Listone</em>: {int(l)} points for {int(sum(role, 'listone', 'cost'))} credits</span>
                        <span>Per season: {seasons.map((s, j) => `${seasonLabel(s)} ${signed(gaps[j], 0)}`).join(', ')}</span>
                      </>,
                      `${ROLE_NAME[role]}: agent ${int(a)}, listone ${int(l)}, gap ${signed(a - l, 0)}; per season ${seasons.map((s, j) => `${seasonLabel(s)} ${signed(gaps[j], 0)}`).join(', ')}`,
                    )}
                  />
                </g>
              );
            })}
          </svg>
          {node}
        </div>
      </div>
      <figcaption>Real points by role, three seasons. Hover for detail.</figcaption>
    </figure>
  );
}
