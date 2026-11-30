import { useMemo } from 'react';
import { int, sections, useReport, combosOf } from './data';
import { Ledger } from './report/Ledger';
import { Splits } from './report/Splits';
import { Scatter } from './report/Scatter';
import { Reasons } from './report/Reasons';
import { Mistakes } from './report/Mistakes';
import { Method } from './report/Method';
import { Empty, Md } from './report/Md';

const LINKS = [
  ['#question', 'The question'],
  ['#method', 'The two methods'],
  ['#split', 'Where they split'],
  ['#why', 'Why'],
  ['#e3', 'Tests'],
  ['#mistakes', 'Agent mistakes'],
  ['#checks', 'Checks'],
] as const;

export default function App() {
  const { data, loading } = useReport();

  const why = useMemo(() => sections(data?.why ?? null), [data]);
  const mistakes = useMemo(() => sections(data?.mistakes ?? null), [data]);
  const reasons = why.filter((s) => s.id?.startsWith('D'));
  const checks = why.find((s) => /agree/i.test(s.heading)) ?? null;
  const overall = why.find((s) => /^overall/i.test(s.heading)) ?? null;
  const tests = why.filter((s) => s.id?.startsWith('E'));
  const reasonOf = useMemo(() => {
    const m = new Map<string, string>();
    reasons.forEach((s) => combosOf(s.body).forEach((k) => s.id && m.set(k, s.id)));
    return m;
  }, [reasons]);

  const nLow = data?.analysis?.n_low_risk ?? data?.agents[0]?.n_low_risk ?? null;
  const rows = data?.comparison?.rows ?? [];
  const splitCount = rows.filter((r) => r.analysis_significant !== r.agent_runs_flagged > 0).length;
  const smallCount = (data?.comparison?.claims ?? []).filter((c) => c.small_cell).length;
  const minCell = data?.comparison?.min_cell_size ?? 30;
  const models = Array.from(new Set((data?.agents ?? []).map((a) => a.model).filter(Boolean))).join(' and ');

  return (
    <>
      <header className="mast">
        <div className="container">
          <a className="mast__mark" href="#top">Churn diagnosis</a>
          <nav aria-label="Sections">
            <ul>
              {LINKS.map(([href, label]) => (
                <li key={href}><a href={href}>{label}</a></li>
              ))}
            </ul>
          </nav>
        </div>
      </header>

      <main id="top">
        <section className="hero">
          <div className="container hero__grid">
            <div className="hero__text">
              <h1>Which service pairs drive churn?</h1>
              <p className="lead">
                An AI agent and I answered it on {nLow === null ? 'the same' : int(nLow)} long-tenure customers.
              </p>
              <a className="btn btn--primary" href="#split">See where we split</a>
            </div>
            {loading ? (
              <p className="empty">Loading the results.</p>
            ) : !data ? (
              <p className="empty">No exported results found. Run webapp/scripts/export_data.py from the project root, then reload.</p>
            ) : (
              <Ledger agents={data.agents} analysis={data.analysis} />
            )}
          </div>
        </section>

        {data && (
          <>
            <section className="question" id="question">
              <div className="container">
                <p className="statement">
                  Among customers who look low-risk, which combinations of services are associated with a churn rate clearly
                  above that group’s baseline, even though each service on its own is not?
                </p>
                <dl className="facts">
                  <div><dt>Product</dt><dd>A churn diagnosis report</dd></div>
                  <div><dt>For</dt><dd>The retention manager, with budget for one campaign</dd></div>
                  <div><dt>Low-risk</dt><dd>Tenure of 24 months or more</dd></div>
                  <div><dt>Data</dt><dd>IBM Telco Customer Churn, fictional, 7,043 customers</dd></div>
                </dl>
              </div>
            </section>

            <section className="method" id="method">
              <div className="container">
                <div className="head">
                  <h2>How each side read the question</h2>
                  <p className="lead">Same data, same first steps. One clause, read two ways.</p>
                </div>
                <Method text={data.method} />
              </div>
            </section>

            <section className="split" id="split">
              <div className="container">
                <div className="head">
                  <h2>Where the answers split</h2>
                  <p className="lead">
                    Same customers, same counts. The verdicts differ on {splitCount === 1 ? 'one combination' : `${splitCount} combinations`}.
                  </p>
                </div>
                <Splits comparison={data.comparison} reasonOf={reasonOf} />
              </div>
            </section>

            <section className="cells" id="cells">
              <div className="container">
                <div className="head head--split">
                  <h2>Every combination, by size</h2>
                  <p className="lead">
                    {smallCount === 0
                      ? `No reported combination sits below ${minCell} customers.`
                      : `${smallCount} reported combinations sit below ${minCell} customers.`}
                  </p>
                </div>
                <Scatter comparison={data.comparison} />
              </div>
            </section>

            <section className="why" id="why">
              <div className="container">
                <div className="head">
                  <h2>Why they differ</h2>
                </div>
                <Reasons entries={reasons} />
                {overall && (
                  <div className="overall">
                    <h3>Overall</h3>
                    <Md text={overall.body} />
                  </div>
                )}
              </div>
            </section>

            <section className="experiment" id="e3">
              <div className="container">
                <div className="head">
                  <h2>Tests on the agent</h2>
                  <p className="lead">
                    Declared before running. E1 asks the same task again; E3 adds one sentence defining the clause.
                  </p>
                </div>
                {tests.length > 0 && (
                  <ol className="rows rows--tests">
                    {tests.map((s) => (
                      <li className="row" id={s.id ?? undefined} key={s.heading}>
                        <div className="row__head">
                          <h3>
                            <span className="row__id">{s.id}</span>
                            {s.heading.replace(/^[A-Z]\d+\s*[—–-]\s*/, '')}
                          </h3>
                        </div>
                        <div className="row__body">
                          <Md text={s.body.replace(/\n---\s*$/, '')} />
                        </div>
                      </li>
                    ))}
                  </ol>
                )}
                <h3 className="experiment__sub">E3 in numbers: the clarified run against my analysis</h3>
                {data.clarified.agents.length === 0 ? (
                  <Empty>Not run yet. Declared in common/plan.md before any run.</Empty>
                ) : (
                  <>
                    <Ledger agents={data.clarified.agents} analysis={data.analysis} />
                    <div className="experiment__table">
                      <Splits comparison={data.clarified.comparison} reasonOf={new Map()} showReason={false} />
                    </div>
                  </>
                )}
              </div>
            </section>

            <section className="band" id="mistakes">
              <div className="container">
                <div className="head">
                  <h2>Where the agent went wrong</h2>
                </div>
                <Mistakes entries={mistakes.filter((s) => s.id?.startsWith('M'))} process={mistakes.find((s) => /^process/i.test(s.heading)) ?? null} />
              </div>
            </section>

            <section className="checks" id="checks">
              <div className="container">
                <div className="head">
                  <h2>What I checked, against what</h2>
                </div>
                {checks ? <div className="sheet"><Md text={checks.body} /></div> : <Empty>No checks recorded yet.</Empty>}
              </div>
            </section>
          </>
        )}
      </main>

      <footer className="colophon">
        <div className="container">
          <p>
            Data: IBM Telco Customer Churn (fictional company), CC-BY-4.0, from Hugging Face. Agent: OpenCode
            {models ? ` with ${models}` : ''}, isolated in its own folder. My analysis: Python, pandas and statsmodels, code
            written with help from Claude. This page only displays exported results and holds no customer rows.
          </p>
          <p className="colophon__meta">
            20595 Business Analytics, Bocconi. {data?.manifest.generated_at ? `Exported ${data.manifest.generated_at.slice(0, 10)}.` : ''}
          </p>
        </div>
      </footer>
    </>
  );
}
