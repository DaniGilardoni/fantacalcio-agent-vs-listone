import type { Findings } from '../types';
import { comboKey, int, pct } from '../data';

/** The hero's sheet: each agent run and my analysis side by side. Rows where the sides agree fade back;
 * rows where they differ carry a tag, and the row that decides the answer carries the accent. */
export function Ledger({ agents, analysis }: { agents: Findings[]; analysis: Findings | null }) {
  const cols: { name: string; sub: string; f: Findings | null }[] = [
    ...agents.map((a, i) => ({ name: agents.length > 1 ? `Agent, run ${i + 1}` : 'Agent', sub: a.model ?? 'model not recorded', f: a })),
    { name: 'My analysis', sub: 'pandas and statsmodels', f: analysis },
  ];
  const claimed = (f: Findings | null) => (f ? f.findings.filter((x) => x.claimed_significant).length : null);
  // The claimed row compares WHICH combinations are claimed, not only how many: 2 and 2 can still differ.
  const claimedSet = (f: Findings | null) =>
    f ? f.findings.filter((x) => x.claimed_significant).map((x) => comboKey(x.combination)).sort().join('|') : null;
  const rows: { label: string; cells: (string | null)[]; point?: boolean; keys?: (string | null)[] }[] = [
    { label: 'Low-risk customers', cells: cols.map((c) => (c.f ? int(c.f.n_low_risk) : null)) },
    { label: 'Baseline churn', cells: cols.map((c) => (c.f ? pct(c.f.baseline_churn_rate, 2) : null)) },
    { label: 'Combinations reported', cells: cols.map((c) => (c.f ? int(c.f.findings.length) : null)) },
    { label: 'Claimed as the answer', cells: cols.map((c) => int(claimed(c.f))), point: true, keys: cols.map((c) => claimedSet(c.f)) },
  ];

  return (
    <figure className="sheet ledger">
      <table>
        <thead>
          <tr>
            <th scope="col">
              <span className="visually-hidden">Measure</span>
            </th>
            {cols.map((c) => (
              <th scope="col" className="num-head" key={c.name}>
                <span className="ledger__name">{c.name}</span>
                <span className="ledger__sub">{c.sub}</span>
              </th>
            ))}
            <th scope="col" className="match-head">Match</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const known = (r.keys ?? r.cells).filter((v): v is string => v !== null);
            const differs = known.length > 1 && new Set(known).size > 1;
            const cls = differs ? (r.point ? 'is-diff is-point' : 'is-diff') : 'is-same';
            return (
              <tr key={r.label} className={cls}>
                <th scope="row">
                  {r.label}
                  {differs && <span className="tag tag--inline">Differs</span>}
                </th>
                {r.cells.map((v, i) => (
                  <td className="num" key={i}>
                    {v ?? 'not run'}
                  </td>
                ))}
                <td className="match">{differs ? <span className="tag">Differs</span> : 'Same'}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <figcaption>
        Low-risk means a tenure of 24 months or more. Each column is read from that side’s findings.json.
      </figcaption>
    </figure>
  );
}
