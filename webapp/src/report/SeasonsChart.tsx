import type { AuctionRandom, AuctionSquad } from '../types';
import { int, seasonLabel, signed } from '../data';
import { useTip } from './Tip';

const W = 820;
const ROW = 96;
const M = { l: 92, r: 128, t: 28, b: 40 };

/**
 * One row per season on a shared points axis: listone squad and agent squad joined by a line
 * (coloured by the winner), the 1,000 random squads as a thin range bar, the hindsight squad as a tick.
 */
export function SeasonsChart({ squads, random }: { squads: AuctionSquad[]; random: AuctionRandom[] }) {
  const { bind, node } = useTip();
  const seasons = random.map((r) => r.season);
  const lo = Math.floor((Math.min(...random.map((r) => r.p5)) - 200) / 500) * 500;
  const hi = Math.ceil((Math.max(...squads.map((s) => s.real_points)) + 150) / 500) * 500;
  const H = M.t + seasons.length * ROW + M.b;
  const x = (v: number) => M.l + ((v - lo) / (hi - lo)) * (W - M.l - M.r);
  const ticks = Array.from({ length: Math.floor((hi - lo) / 1000) + 1 }, (_, i) => Math.ceil(lo / 1000) * 1000 + i * 1000).filter((t) => t <= hi);
  const pick = (s: string, k: AuctionSquad['strategy']) => squads.find((q) => q.season === s && q.strategy === k);

  return (
    <figure className="chart">
      <div className="legend" aria-hidden="true">
        <span className="legend__item"><i className="dot dot--b" />Agent</span>
        <span className="legend__item"><i className="dot dot--a" /><em>Listone</em></span>
        <span className="legend__item"><i className="swatch swatch--tick" />Best possible</span>
        <span className="legend__item"><i className="swatch swatch--band" />Random squads (90%)</span>
      </div>
      <div className="chart__scroll" role="region" aria-label="Chart, scrolls sideways on small screens" tabIndex={0}>
        <div className="chart__box">
          <svg viewBox={`0 0 ${W} ${H}`} role="group" aria-label="Real season points of each squad, per season">
            {ticks.map((t) => (
              <g key={t}>
                <line className="grid" x1={x(t)} x2={x(t)} y1={M.t - 8} y2={H - M.b} />
                <text className="axis" x={x(t)} y={H - M.b + 22} textAnchor="middle">{int(t)}</text>
              </g>
            ))}
            <text className="axis axis--title" x={x((lo + hi) / 2)} y={H - 4} textAnchor="middle">squad real points</text>
            <text className="axis axis--head" x={W - M.r + 20} y={M.t - 10}>gap</text>
            {seasons.map((s, i) => {
              const r = random[i];
              const a = pick(s, 'agent');
              const l = pick(s, 'listone');
              const h = pick(s, 'hindsight');
              if (!a || !l || !h) return null;
              const gap = a.real_points - l.real_points;
              const cy = M.t + i * ROW + ROW / 2;
              const win = gap >= 0 ? 'b' : 'a';
              return (
                <g key={s}>
                  {i > 0 && <line className="row-rule" x1={8} x2={W - 8} y1={cy - ROW / 2} y2={cy - ROW / 2} />}
                  <text className="axis axis--row axis--season" x={8} y={cy} dominantBaseline="middle">{seasonLabel(s)}</text>
                  <rect className="rand" x={x(r.p5)} y={cy - 5} width={x(r.p95) - x(r.p5)} height={10} rx={5} />
                  <line className="hind" x1={x(h.real_points)} x2={x(h.real_points)} y1={cy - 16} y2={cy + 16} />
                  <line className={`link link--${win}`} x1={x(l.real_points)} x2={x(a.real_points)} y1={cy} y2={cy} />
                  <circle className="mark mark--a" cx={x(l.real_points)} cy={cy} r={9} />
                  <circle className="mark mark--b" cx={x(a.real_points)} cy={cy} r={9} />
                  <text className="label label--sm" x={x(a.real_points)} y={cy - 18} textAnchor="middle">{int(a.real_points)}</text>
                  <text className="label label--sm label--muted" x={x(l.real_points)} y={cy + 30} textAnchor="middle">{int(l.real_points)}</text>
                  <text className={`gap gap--${gap >= 0 ? 'win' : 'loss'}`} x={W - M.r + 20} y={cy - 2} dominantBaseline="middle">{signed(gap, 0)}</text>
                  <text className={`axis gap-note gap--${gap >= 0 ? 'win' : 'loss'}`} x={W - M.r + 20} y={cy + 20} dominantBaseline="middle">{gap >= 0 ? 'agent wins' : 'agent loses'}</text>
                  <rect
                    className="hit"
                    x={0}
                    y={cy - ROW / 2}
                    width={W}
                    height={ROW}
                    {...bind(
                      (x((a.real_points + l.real_points) / 2) / W) * 100,
                      ((i === 0 ? cy + 22 : cy - 30) / H) * 100,
                      <>
                        <strong>{seasonLabel(s)}</strong>
                        <span>Agent squad: {int(a.real_points)} points</span>
                        <span><em>Listone</em> squad: {int(l.real_points)} points</span>
                        <span>Best squad possible: {int(h.real_points)}</span>
                        <span>Random squads: {int(r.p5)} to {int(r.p95)}</span>
                      </>,
                      `${seasonLabel(s)}: agent ${int(a.real_points)}, listone ${int(l.real_points)}, gap ${signed(gap, 0)}, best possible ${int(h.real_points)}, random squads ${int(r.p5)} to ${int(r.p95)}`,
                      i === 0 ? 'below' : 'above',
                    )}
                  />
                </g>
              );
            })}
          </svg>
          {node}
        </div>
      </div>
      <figcaption>Hover a season for values.</figcaption>
    </figure>
  );
}
