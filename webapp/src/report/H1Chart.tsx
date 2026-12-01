import type { OosRow } from '../types';
import { fmt, seasonLabel, signed } from '../data';
import { useTip } from './Tip';

const W = 720;
const H = 300;
const M = { l: 52, r: 24, t: 20, b: 44 };

/** Out-of-sample R² per test season: price only (A) against price + last season (B). */
export function H1Chart({ rows, main }: { rows: OosRow[]; main: string }) {
  const { bind, node } = useTip();
  const top = Math.ceil((Math.max(...rows.map((r) => Math.max(r.r2_a, r.r2_b))) + 0.05) * 10) / 10;
  const x = (i: number) => M.l + ((i + 0.5) * (W - M.l - M.r)) / rows.length;
  const y = (v: number) => M.t + (1 - v / top) * (H - M.t - M.b);
  const ticks = Array.from({ length: Math.round(top / 0.1) + 1 }, (_, i) => i * 0.1);
  const band = (W - M.l - M.r) / rows.length;

  return (
    <figure className="chart">
      <div className="legend" aria-hidden="true">
        <span className="legend__item"><i className="dot dot--a" />A · price only</span>
        <span className="legend__item"><i className="dot dot--b" />B · price + last season</span>
      </div>
      <div className="chart__scroll" role="region" aria-label="Chart, scrolls sideways on small screens" tabIndex={0}>
      <div className="chart__box">
        <svg viewBox={`0 0 ${W} ${H}`} role="group" aria-label="Out-of-sample R² for each test season, models A and B">
          {ticks.map((t) => (
            <g key={t}>
              <line className="grid" x1={M.l} x2={W - M.r} y1={y(t)} y2={y(t)} />
              <text className="axis" x={M.l - 10} y={y(t)} textAnchor="end" dominantBaseline="middle">{t.toFixed(1)}</text>
            </g>
          ))}
          <text className="axis axis--title" x={14} y={M.t + (H - M.t - M.b) / 2} transform={`rotate(-90 14 ${M.t + (H - M.t - M.b) / 2})`} textAnchor="middle">R² out of sample</text>
          {rows.map((r, i) => {
            const isMain = r.test_season === main;
            return (
              <g key={r.test_season} className={isMain ? 'is-main' : undefined}>
                {isMain && <rect className="band" x={x(i) - band / 2 + 4} y={M.t} width={band - 8} height={H - M.t - M.b} rx={4} />}
                <line className="stem" x1={x(i)} x2={x(i)} y1={y(r.r2_a)} y2={y(r.r2_b)} />
                <circle className="mark mark--a" cx={x(i)} cy={y(r.r2_a)} r={7} />
                <circle className="mark mark--b" cx={x(i)} cy={y(r.r2_b)} r={7} />
                <text className="axis" x={x(i)} y={H - M.b + 22} textAnchor="middle">{seasonLabel(r.test_season)}</text>
                {isMain && (
                  <text className="label" x={x(i)} y={y(Math.max(r.r2_a, r.r2_b)) - 16} textAnchor="middle">gain {signed(r.r2_gain, 3)}</text>
                )}
                <rect
                  className="hit"
                  x={x(i) - band / 2}
                  y={M.t}
                  width={band}
                  height={H - M.t - M.b}
                  {...bind(
                    (x(i) / W) * 100,
                    (y(Math.max(r.r2_a, r.r2_b)) / H) * 100,
                    <>
                      <strong>Test season {seasonLabel(r.test_season)}</strong>
                      <span>A price only: {fmt(r.r2_a, 3)}</span>
                      <span>B + last season: {fmt(r.r2_b, 3)}</span>
                      <span>Gain: {signed(r.r2_gain, 3)}</span>
                    </>,
                    `Test season ${seasonLabel(r.test_season)}: A ${fmt(r.r2_a, 3)}, B ${fmt(r.r2_b, 3)}, gain ${signed(r.r2_gain, 3)}`,
                  )}
                />
              </g>
            );
          })}
        </svg>
        {node}
      </div>
      </div>
      <figcaption>Each season is predicted from the other five. Hover or tab through the seasons for the values.</figcaption>
    </figure>
  );
}
