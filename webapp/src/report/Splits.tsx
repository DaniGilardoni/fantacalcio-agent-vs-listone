import type { Comparison, ComparisonRow } from '../types';
import { int, pct } from '../data';
import { Empty } from './Md';

const range = (lo: number | null, hi: number | null, f: (v: number | null) => string) =>
  lo === null ? '–' : lo === hi ? f(lo) : `${f(lo)} to ${f(hi)}`;

function Verdict({ text }: { text: string }) {
  return <span className={text.startsWith('claimed') ? 'verdict verdict--claimed' : 'verdict'}>{text}</span>;
}

const isSplit = (r: ComparisonRow) => r.analysis_significant !== r.agent_runs_flagged > 0;
const oneSide = (r: ComparisonRow) => !isSplit(r) && (!r.analysis_reported || r.agent_runs_reporting === 0);
const rank = (r: ComparisonRow) => (isSplit(r) ? 2 : oneSide(r) ? 1 : 0);

function verdict(r: ComparisonRow, side: 'mine' | 'agent'): string {
  if (side === 'mine') return !r.analysis_reported ? 'not analysed' : r.analysis_significant ? 'claimed' : 'not claimed';
  if (r.agent_runs_reporting === 0) return 'not reported';
  return r.agent_runs_flagged > 0 ? `claimed in ${r.agent_runs_flagged} of ${r.agent_runs_total}` : 'not claimed';
}

/** The combinations where the two sides say something different, or where the agent reported at all. */
export function Splits({ comparison, reasonOf, showReason = true }: { comparison: Comparison | null; reasonOf: Map<string, string>; showReason?: boolean }) {
  if (!comparison) return <Empty>The comparison has not been run yet.</Empty>;
  const rows = comparison.rows
    .filter((r) => r.status !== 'neither' || r.agent_runs_reporting > 0)
    .sort((a, b) => rank(b) - rank(a) || (b.analysis_n ?? 0) - (a.analysis_n ?? 0));
  if (rows.length === 0) return <Empty>Neither side reported a combination yet.</Empty>;

  return (
    <div className="table-wrap">
      <table className="splits">
        <thead>
          <tr>
            <th scope="col">Outcome</th>
            <th scope="col">Combination</th>
            <th scope="col" className="num-head">My n</th>
            <th scope="col" className="num-head">My churn</th>
            <th scope="col">My verdict</th>
            <th scope="col" className="num-head">Agent n</th>
            <th scope="col" className="num-head">Agent churn</th>
            <th scope="col">Agent verdict</th>
            {showReason && <th scope="col">Reason</th>}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const reason = reasonOf.get(r.combination_key);
            return (
              <tr key={r.combination_key} className={isSplit(r) ? 'is-split' : oneSide(r) ? 'is-one' : 'is-agree'}>
                <td data-label="Outcome">
                  {isSplit(r) ? <span className="tag">Split</span> : oneSide(r) ? <span className="tag tag--line">One side only</span> : 'Agree'}
                </td>
                <th scope="row">{r.combination.split(' & ').map((p, i) => <span className="item" key={i}>{p}</span>)}</th>
                <td className="num" data-label="My n">{int(r.analysis_n)}</td>
                <td className="num" data-label="My churn">{pct(r.analysis_churn_rate)}</td>
                <td data-label="My verdict"><Verdict text={verdict(r, 'mine')} /></td>
                <td className="num" data-label="Agent n">{range(r.agent_n_min, r.agent_n_max, int)}</td>
                <td className="num" data-label="Agent churn">{range(r.agent_churn_rate_min, r.agent_churn_rate_max, pct)}</td>
                <td data-label="Agent verdict"><Verdict text={verdict(r, 'agent')} /></td>
                {showReason && <td data-label="Reason">{reason ? <a href={`#${reason}`}>{reason}</a> : 'agree'}</td>}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
