import type { Forecast, OosRow } from '../types';
import { fmt, seasonLabel } from '../data';
import { useTip } from './Tip';

const W = 720;
const ROW = 34;
const M = { l: 200, r: 28, t: 12, b: 40 };
const ITEMS = [
  ['r2_a', 'R² price only'],
  ['r2_b', 'R² + last season'],
  ['r2_gain', 'Gain from last season'],
] as const;

/** The agent's H1 forecast (no data) against the real result, for each forecast season. */
export function ForecastChart({ forecasts, real }: { forecasts: Forecast[]; real: OosRow[] }) {
  const { bind, node } = useTip();
  const groups = forecasts.map((f) => ({ f, r: real.find((x) => x.test_season === f.season) })).filter((g) => g.r);
  const rows = groups.flatMap((g, gi) => ITEMS.map(([k, name], ii) => ({ season: g.f.season, k, name, fc: g.f.h1[k], re: g.r![k], i: gi * (ITEMS.length + 1) + ii, gi })));
  const nRows = groups.length * (ITEMS.length + 1) - 1;
  const H = M.t + M.b + nRows * ROW;
  const top = 0.7;
  const x = (v: number) => M.l + (Math.max(0, v) / top) * (W - M.l - M.r);
  const y = (i: number) => M.t + i * ROW + ROW / 2;
  const ticks = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7];

  return (
    <figure className="chart">
      <div className="legend" aria-hidden="true">
        <span className="legend__item"><i className="dot dot--a" />Real (my analysis)</span>
        <span className="legend__item"><i className="dot dot--fc" />Agent's forecast, before seeing data</span>
      </div>
      <div className="chart__scroll" role="region" aria-label="Chart, scrolls sideways on small screens" tabIndex={0}>
      <div className="chart__box">
        <svg viewBox={`0 0 ${W} ${H}`} role="group" aria-label="Forecast against real R² for each forecast season">
          {ticks.map((t) => (
            <g key={t}>
              <line className="grid" x1={x(t)} x2={x(t)} y1={M.t - 4} y2={H - M.b + 4} />
              <text className="axis" x={x(t)} y={H - M.b + 22} textAnchor="middle">{t.toFixed(1)}</text>
            </g>
          ))}
          {groups.map((g, gi) => (
            <text key={g.f.season} className="axis axis--group" x={8} y={y(gi * (ITEMS.length + 1)) - 2} dominantBaseline="middle">{seasonLabel(g.f.season)}</text>
          ))}
          {rows.map((r) => (
            <g key={`${r.season}-${r.k}`}>
              <text className="axis axis--row" x={M.l - 12} y={y(r.i)} textAnchor="end" dominantBaseline="middle">{r.name}</text>
              <line className="stem stem--miss" x1={x(r.re)} x2={x(r.fc)} y1={y(r.i)} y2={y(r.i)} />
              <circle className="mark mark--a" cx={x(r.re)} cy={y(r.i)} r={6.5} />
              <circle className="mark mark--fc" cx={x(r.fc)} cy={y(r.i)} r={6.5} />
              <rect
                className="hit"
                x={M.l}
                y={y(r.i) - ROW / 2}
                width={W - M.l - M.r}
                height={ROW}
                {...bind(
                  (x(Math.max(r.fc, r.re)) / W) * 100,
                  (y(r.i) / H) * 100,
                  <>
                    <strong>{seasonLabel(r.season)} · {r.name}</strong>
                    <span>Forecast {fmt(r.fc, 2)} · real {fmt(r.re, 3)}</span>
                    <span>{r.fc > r.re ? `${fmt(r.fc / Math.max(r.re, 1e-9), 1)}× too high` : 'at or below the real value'}</span>
                  </>,
                  `${seasonLabel(r.season)} ${r.name}: forecast ${fmt(r.fc, 2)}, real ${fmt(r.re, 3)}`,
                )}
              />
            </g>
          ))}
        </svg>
        {node}
      </div>
      </div>
      <figcaption>Real values for a season come from fitting on the other five seasons, as the forecast task described.</figcaption>
    </figure>
  );
}
