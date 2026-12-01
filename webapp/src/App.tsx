import { useMemo, useState } from 'react';
import type { CSSProperties, ReactNode } from 'react';
import { combosOf, items, prose, sections, subsections, useReport } from './data';
import type { ComparisonRow, Findings } from './types';
import { Ledger } from './report/Ledger';
import { Splits } from './report/Splits';
import { Scatter } from './report/Scatter';
import { Empty, Md } from './report/Md';
import { CountUp, useDeck, useSlideReveal } from './report/motion';

const SLIDES = [
  ['title', 'Start'],
  ['problem', 'The problem'],
  ['agent', 'Why an agent'],
  ['memo', 'The memo'],
  ['methods', 'Two readings'],
  ['result', 'The result'],
  ['differences', 'The differences'],
  ['test', 'The test'],
  ['wrong', 'What went wrong'],
  ['conclusion', 'Conclusion'],
  ['next', 'Next time'],
] as const;
const SLIDE_IDS = SLIDES.map(([id]) => id);

/** Each child of a slide that should arrive in turn gets data-rv and an index for its delay. */
const rv = (i: number): { 'data-rv': string; style: CSSProperties } => ({ 'data-rv': '', style: { '--i': i } as CSSProperties });

function Slide({ id, title, tone, children }: { id: string; title?: string; tone?: 'paper' | 'ink'; children: ReactNode }) {
  return (
    <section className={`slide${tone ? ` slide--${tone}` : ''}`} id={id} aria-labelledby={title ? `${id}-h` : undefined}>
      <div className="container">
        {title && <h2 id={`${id}-h`} {...rv(0)}>{title}</h2>}
        {children}
      </div>
    </section>
  );
}

/** "D01: text" → { id: "D01", text } */
const tagged = (s: string) => {
  const m = s.match(/^([A-Z]\d+):\s*(.*)$/);
  return m ? { id: m[1], text: m[2] } : { id: null, text: s };
};

function verdicts(r: ComparisonRow | undefined) {
  if (!r) return null;
  const mine = !r.analysis_reported ? 'not analysed' : r.analysis_significant ? 'claimed' : 'not claimed';
  const agent = r.agent_runs_reporting === 0 ? 'not reported' : r.agent_runs_flagged > 0 ? 'claimed' : 'not claimed';
  return { mine, agent, split: r.analysis_significant !== r.agent_runs_flagged > 0 };
}

function Scoreboard({ agents, mine }: { agents: Findings[]; mine: Findings | null }) {
  if (!mine || agents.length === 0) return <Empty>Both sides are needed for the scoreboard.</Empty>;
  // agents round to a few decimals: equal to 4 significant digits counts as the same value
  const same = (f: (x: Findings) => number) => agents.every((a) => Math.abs(f(a) - f(mine)) <= Math.abs(f(mine)) * 1e-4);
  const inAll = agents.length === 2 ? 'same in both agent runs' : `same in all ${agents.length} agent runs`;
  const agentClaims = Array.from(new Set(agents.map((a) => a.findings.filter((x) => x.claimed_significant).length)));
  const myClaims = mine.findings.filter((x) => x.claimed_significant).length;
  return (
    <div className="score">
      <div className="score__row" {...rv(1)}>
        <span className="score__label">Low-risk customers</span>
        <span className="score__val"><CountUp to={mine.n_low_risk} /></span>
        <span className="score__tag">{same((x) => x.n_low_risk) ? inAll : 'differs'}</span>
      </div>
      <div className="score__row" {...rv(2)}>
        <span className="score__label">Baseline churn</span>
        <span className="score__val"><CountUp to={mine.baseline_churn_rate * 100} decimals={2} suffix="%" /></span>
        <span className="score__tag">{same((x) => x.baseline_churn_rate) ? inAll : 'differs'}</span>
      </div>
      <div className="score__versus" {...rv(3)}>
        <span className="score__label">Combinations claimed as the answer</span>
        <div className="versus">
          <div className="versus__side">
            <span className="versus__who">Agent</span>
            <span className="versus__num">{agentClaims.join(' / ')}</span>
            <span className="versus__note">{agents.length === 2 ? 'in both runs' : `in all ${agents.length} runs`}</span>
          </div>
          <span className="versus__vs" aria-hidden="true">vs</span>
          <div className="versus__side versus__side--me">
            <span className="versus__who">Me</span>
            <span className="versus__num">{myClaims}</span>
            <span className="versus__note">two pairs</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const { data, loading } = useReport();
  const ready = !!data;
  useSlideReveal(ready);
  const { progress, current } = useDeck(SLIDE_IDS, ready);
  const [reading, setReading] = useState<'agent' | 'me'>('agent');
  const [tested, setTested] = useState(false);

  const story = useMemo(() => sections(data?.presentation ?? null), [data]);
  const why = useMemo(() => sections(data?.why ?? null), [data]);
  const body = (re: RegExp) => story.find((s) => re.test(s.heading))?.body ?? null;

  const comboOfD = useMemo(() => {
    const m = new Map<string, string>();
    why.filter((s) => s.id?.startsWith('D')).forEach((s) => s.id && combosOf(s.body)[0] && m.set(s.id, combosOf(s.body)[0]));
    return m;
  }, [why]);
  const rowByKey = useMemo(() => new Map((data?.comparison?.rows ?? []).map((r) => [r.combination_key, r])), [data]);
  const allAgents = [...(data?.agents ?? []), ...(data?.clarified.agents ?? [])];

  return (
    <>
      <div className="deckbar">
        <a className="deckbar__mark" href="#title">Churn diagnosis</a>
        <span className="deckbar__where">
          {SLIDES[current]?.[1]} <span className="deckbar__count">{current + 1} / {SLIDES.length}</span>
        </span>
        <span className="deckbar__progress" style={{ transform: `scaleX(${progress})` }} aria-hidden="true" />
      </div>

      <main>
        <section className="slide slide--title is-in" id="title" aria-labelledby="title-h">
          <div className="container title__grid">
            <div>
              <h1 id="title-h">An AI agent against my own analysis</h1>
              <p className="lead">One churn question, two analyses, and why their answers differ.</p>
              <a className="btn btn--primary" href="#problem">Start</a>
              <p className="hint">Press → to move on, ← to go back.</p>
            </div>
            <ol className="agenda" aria-label="Slides">
              {SLIDES.slice(1).map(([id, label]) => (
                <li key={id}><a href={`#${id}`}>{label}</a></li>
              ))}
            </ol>
          </div>
        </section>

        {loading && <p className="container empty">Loading the results.</p>}
        {!loading && !data && <p className="container empty">No exported results found. Run webapp/scripts/export_data.py, then reload.</p>}

        {data && (
          <>
            <Slide id="problem" title="The problem" tone="paper">
              <div className="problem">
                <div className="problem__text" {...rv(1)}><Md text={body(/problem/i) ?? ''} /></div>
                <div className="bigstat" {...rv(2)}>
                  <span className="bigstat__num"><CountUp to={561} /></span>
                  <span className="bigstat__of">of <CountUp to={data.analysis?.n_low_risk ?? 3927} /> long-tenure customers still left</span>
                </div>
              </div>
            </Slide>

            <Slide id="agent" title="Why an AI agent">
              <div className="duo">
                {subsections(body(/agent/i)).map((s, i) => (
                  <article key={s.heading} className={`duo__card${i === 1 ? ' duo__card--risk' : ''}`} {...rv(i + 1)}>
                    <h3>{s.heading}</h3>
                    <Md text={s.body} />
                  </article>
                ))}
              </div>
            </Slide>

            <Slide id="memo" title="The memo to the agent" tone="paper">
              <p className="lead" {...rv(1)}>Two files, written before the agent saw the data. It never saw my code.</p>
              <div className="files">
                {subsections(body(/memo/i)).map((s, i) => (
                  <article key={s.heading} className="file" {...rv(i + 2)}>
                    <h3 className="file__name">{s.heading}</h3>
                    <ul>{items(s.body).map((t) => <li key={t}>{t}</li>)}</ul>
                  </article>
                ))}
              </div>
            </Slide>

            <Slide id="methods" title="Same data, two readings">
              <fieldset className="seg" {...rv(1)}>
                <legend className="visually-hidden">Whose reading</legend>
                <input type="radio" name="reading" id="r-agent" checked={reading === 'agent'} onChange={() => setReading('agent')} />
                <label htmlFor="r-agent">The agent</label>
                <input type="radio" name="reading" id="r-me" checked={reading === 'me'} onChange={() => setReading('me')} />
                <label htmlFor="r-me">Me</label>
              </fieldset>
              {(['agent', 'me'] as const).map((who) => {
                const b = body(who === 'agent' ? /agent's reading/i : /my reading/i);
                return (
                  <div key={who} className={`reading reading--${who}`} hidden={reading !== who} {...rv(2)}>
                    <ol className="reading__steps">{items(b).map((t) => <li key={t}>{t}</li>)}</ol>
                    <div className="reading__verdict"><Md text={prose(b)} /></div>
                  </div>
                );
              })}
            </Slide>

            <Slide id="result" title="The result" tone="paper">
              <Scoreboard agents={data.agents} mine={data.analysis} />
            </Slide>

            <Slide id="differences" title="Where the answers split">
              <div className="cards3">
                {items(body(/differences/i)).map((t, i) => {
                  const { id, text } = tagged(t);
                  const v = verdicts(id ? rowByKey.get(comboOfD.get(id) ?? '') : undefined);
                  const [name, ...rest] = text.split(/:\s(.+)/);
                  return (
                    <article key={t} className={`dcard${v?.split ? ' dcard--split' : ''}`} {...rv(i + 1)}>
                      <span className={`tag${v?.split ? '' : ' tag--line'}`}>{v?.split ? 'Split' : 'One side only'}</span>
                      <h3>{name}</h3>
                      <p>{rest.join(' ')}</p>
                      {v && (
                        <dl className="dcard__v">
                          <div><dt>Me</dt><dd className={v.mine === 'claimed' ? 'is-claimed' : ''}>{v.mine}</dd></div>
                          <div><dt>Agent</dt><dd className={v.agent === 'claimed' ? 'is-claimed' : ''}>{v.agent}</dd></div>
                        </dl>
                      )}
                    </article>
                  );
                })}
              </div>
            </Slide>

            <Slide id="test" title="One sentence, two more runs" tone="paper">
              <div className="test">
                <div {...rv(1)}><Md text={prose(body(/the test/i))} /></div>
                <button type="button" className="btn btn--primary" aria-expanded={tested} aria-controls="test-out" onClick={() => setTested((x) => !x)} {...rv(2)}>
                  {tested ? 'Hide what happened' : 'Add the sentence'}
                </button>
                <ol id="test-out" className={`outcome${tested ? ' is-open' : ''}`} hidden={!tested}>
                  {items(body(/the test/i)).map((t, i) => (
                    <li key={t} style={{ '--i': i } as CSSProperties}><Md text={t} inline /></li>
                  ))}
                </ol>
              </div>
            </Slide>

            <Slide id="wrong" title="What went wrong" tone="ink">
              <div className="cards3">
                {items(body(/went wrong/i)).map((t, i) => {
                  const { id, text } = tagged(t);
                  return (
                    <article key={t} className="mcard" {...rv(i + 1)}>
                      <span className="mcard__id">{id}</span>
                      <p>{text}</p>
                    </article>
                  );
                })}
              </div>
            </Slide>

            <Slide id="conclusion" title="Conclusion" tone="paper">
              <ul className="claims">
                {items(body(/conclusion/i)).map((t, i) => <li key={t} {...rv(i + 1)}><Md text={t} inline /></li>)}
              </ul>
            </Slide>

            <Slide id="next" title="What I would do next time">
              <ol className="steps6">
                {items(body(/next time/i)).map((t, i) => <li key={t} {...rv(i + 1)}>{t}</li>)}
              </ol>
            </Slide>

            <section className="appendix" id="appendix" aria-labelledby="appendix-h">
              <div className="container">
                <h2 id="appendix-h">Appendix: the full evidence</h2>
                <details>
                  <summary>Every run against my analysis, and every combination</summary>
                  <Ledger agents={data.agents} analysis={data.analysis} />
                  <div className="appendix__gap"><Splits comparison={data.comparison} reasonOf={new Map(Array.from(comboOfD, ([d, k]) => [k, d]))} /></div>
                  <div className="appendix__gap"><Scatter comparison={data.comparison} /></div>
                </details>
                <details>
                  <summary>The clarified task (E3), in numbers</summary>
                  <Ledger agents={data.clarified.agents} analysis={data.analysis} />
                  <div className="appendix__gap"><Splits comparison={data.clarified.comparison} reasonOf={new Map()} showReason={false} /></div>
                </details>
                <details>
                  <summary>Why they differ: full report</summary>
                  {data.why ? <Md text={data.why} /> : <Empty>Not exported.</Empty>}
                </details>
                <details>
                  <summary>Where the agent went wrong: full report</summary>
                  {data.mistakes ? <Md text={data.mistakes} /> : <Empty>Not exported.</Empty>}
                </details>
                <details>
                  <summary>The two methods in full</summary>
                  {data.method ? <Md text={data.method} /> : <Empty>Not exported.</Empty>}
                </details>
                <details>
                  <summary>The memo files, as the agent received them</summary>
                  {data.memoTask && <Md text={data.memoTask} />}
                  {data.memoRules && <Md text={data.memoRules} />}
                </details>
              </div>
            </section>
          </>
        )}
      </main>

      <footer className="colophon">
        <div className="container">
          <p>
            Data: IBM Telco Customer Churn (fictional), CC-BY-4.0. Agent: OpenCode with{' '}
            {Array.from(new Set(allAgents.map((a) => a.model).filter(Boolean))).join(' and ') || 'free models'}, isolated in its own
            folder. My analysis: Python, pandas and statsmodels, code written with help from Claude. No customer rows on this page.
          </p>
          <p className="colophon__meta">20595 Business Analytics, Bocconi.</p>
        </div>
      </footer>
    </>
  );
}
