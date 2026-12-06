import { int, signed } from '../data';

/** The agent's three-season lead against the usual gap between two random squads (the plan's draw line). */
export function LuckGauge({ gap, luck }: { gap: number; luck: number }) {
  const top = Math.ceil((Math.max(Math.abs(gap), luck) * 1.15) / 100) * 100;
  const pct = (v: number) => `${(Math.min(Math.abs(v), top) / top) * 100}%`;
  const won = Math.abs(gap) >= luck;
  return (
    <figure className="gauge" aria-label={`Agent lead ${signed(gap, 0)} points over three seasons; project draw threshold ${int(luck)} points. ${won ? 'Above the threshold.' : 'Below the threshold: a draw under the plan.'} This is not a significance test.`}>
      <div className="gauge__track" aria-hidden="true">
        <span className="gauge__luck" style={{ width: pct(luck) }}>
          <span className="gauge__luck-l">rule: {int(luck)}</span>
        </span>
        <span className="gauge__bar" style={{ width: pct(gap) }} />
        <span className="gauge__val" style={{ left: pct(gap) }}>{signed(gap, 0)}</span>
      </div>
      <div className="gauge__axis" aria-hidden="true">
        <span>0</span>
        <span>{int(top)} points</span>
      </div>
    </figure>
  );
}
