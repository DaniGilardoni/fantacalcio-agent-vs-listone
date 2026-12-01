import { useEffect, useMemo } from 'react';
import type { CSSProperties, ReactNode } from 'react';
import { fmt, items, prose, sections, seasonLabel, signed, subsections, useReport } from './data';
import type { ReportData } from './types';
import { Empty, Md } from './report/Md';
import { CountUp, useDeck, useSlideReveal } from './report/motion';
import { H1Chart } from './report/H1Chart';
import { CellsChart } from './report/CellsChart';
import { ForecastChart } from './report/ForecastChart';
import { SignsGrid } from './report/SignsGrid';
import { ROLES, ROLE_NAME, RoleBadge } from './report/roles';

const SLIDES = [
  ['title', 'Kick-off'],
  ['question', 'The question'],
  ['data', 'The pitch'],
  ['lineup', 'Line-ups'],
  ['half1', '1st half · forecast'],
  ['half2', '2nd half · analysis'],
  ['answer', 'Replay · H1'],
  ['cells', 'Replay · H2'],
  ['var', 'VAR check'],
  ['wrong', 'Cards'],
  ['fulltime', 'Full time'],
  ['auction', 'My auction'],
] as const;
const SLIDE_IDS = SLIDES.map(([id]) => id);

/** Each child of a slide that should arrive in turn gets data-rv and an index for its delay. */
const rv = (i: number): { 'data-rv': string; style: CSSProperties } => ({ 'data-rv': '', style: { '--i': i } as CSSProperties });

function Slide({ id, title, kicker, tone = 'paper', children }: { id: string; title: string; kicker?: string; tone?: 'paper' | 'pitch' | 'night'; children: ReactNode }) {
  return (
    <section className={`slide slide--${tone}`} id={id} aria-labelledby={`${id}-h`}>
      <div className="container">
        {kicker && <p className="kicker" {...rv(0)}>{kicker}</p>}
        <h2 id={`${id}-h`} {...rv(0)}>{title}</h2>
        {children}
      </div>
    </section>
  );
}

/** "X: text" → { key: "X", text } ; "M01 [yellow]: text" → { key: "M01", flag: "yellow", text } */
const tagged = (s: string) => {
  const m = s.match(/^([A-Z]\d*)\s*(?:\[(\w+)\])?:\s*(.*)$/);
  return m ? { key: m[1], flag: m[2] ?? null, text: m[3] } : { key: null, flag: null, text: s };
};

function Pitch() {
  return (
    <svg className="pitch" viewBox="0 0 1050 680" aria-hidden="true" preserveAspectRatio="xMidYMid slice">
      <g fill="none" stroke="currentColor" strokeWidth="3">
        <rect x="20" y="20" width="1010" height="640" />
        <line x1="525" y1="20" x2="525" y2="660" />
        <circle cx="525" cy="340" r="92" />
        <rect x="20" y="138" width="165" height="404" />
        <rect x="865" y="138" width="165" height="404" />
        <rect x="20" y="248" width="55" height="184" />
        <rect x="975" y="248" width="55" height="184" />
        <path d="M185 268 A92 92 0 0 1 185 412" />
        <path d="M865 268 A92 92 0 0 0 865 412" />
      </g>
      <circle cx="525" cy="340" r="5" fill="currentColor" />
    </svg>
  );
}

/** Big match scoreboard: the agent (home) against the real result (away). */
function MatchScore({ minute, agent, real, verdict, ok }: { minute: string; agent: string; real: string; verdict: string; ok: boolean }) {
  return (
    <div className={`match ${ok ? 'match--ok' : 'match--miss'}`} {...rv(1)} aria-label={`${minute}: agent ${agent}, real result ${real}. ${verdict}`}>
      <span className="match__min">{minute}</span>
      <div className="match__teams" aria-hidden="true">
        <span className="match__team">Agent</span>
        <span className="match__val">{agent}</span>
        <span className="match__sep">|</span>
        <span className="match__val match__val--real">{real}</span>
        <span className="match__team">Real</span>
      </div>
      <span className="match__verdict">{ok ? '✔' : '✖'} {verdict}</span>
    </div>
  );
}

const FIELD_NAME: Record<string, string> = { p_value: 'p-values', q_value: 'q-values', ci_low: 'lower interval bounds', ci_high: 'upper interval bounds' };

function Versus({ data }: { data: ReportData }) {
  const { agents, compSummary, real } = data;
  if (!real || agents.length === 0) return <Empty>The agent runs and the real result are both needed for the scoreboard.</Empty>;
  const same = agents.length > 1 && agents.every((a) => JSON.stringify(a.findings.h2_cells) === JSON.stringify(agents[0].findings.h2_cells) && a.findings.h1_main.r2_gain === agents[0].findings.h1_main.r2_gain);
  return (
    <>
      <div className="boards">
        {agents.map((a, i) => {
          const s = compSummary.find((c) => c.run_id === a.run.run_id);
          return (
            <article key={a.run.run_id} className="board" {...rv(i + 1)}>
              <header className="board__head">
                <span>Analysis run {i + 1}</span>
                <span className="board__mode">{a.run.mode ?? ''}</span>
              </header>
              <div className="board__score" aria-label={`${s?.status.match ?? 0} numbers match, ${s?.status.differs ?? 0} differ`}>
                <span className="board__n board__n--ok"><CountUp to={s?.status.match ?? 0} /></span>
                <span className="board__dash" aria-hidden="true">–</span>
                <span className="board__n"><CountUp to={s?.status.differs ?? 0} /></span>
              </div>
              <div className="board__legend"><span>match</span><span>differ</span></div>
              <p className="board__note">of {s?.n_total ?? '–'} numbers checked against the real result · gain {signed(a.findings.h1_main.r2_gain, 3)}</p>
            </article>
          );
        })}
      </div>
      {same && <p className="callout" {...rv(3)}>The two runs, one approved step by step and one working alone, produced the same numbers to the last digit.</p>}
      <div className="diffs" {...rv(4)}>
        <h3>What the differences are</h3>
        <ul>
          {(compSummary[0]?.differs_by ?? []).map((d) => (
            <li key={`${d.section}-${d.field}`}>
              <span className="diffs__n">{d.n}</span> {FIELD_NAME[d.field] ?? d.field} in {d.section === 'h2_cells' ? 'the 12 cells' : 'the coefficients'}
              <span className="diffs__max">largest gap {d.field.startsWith('ci') ? `${fmt(d.max_abs_diff, 1)} points` : fmt(d.max_abs_diff, 4)}</span>
            </li>
          ))}
        </ul>
        <p>All come from one convention: the agent used t-distribution p-values and intervals, the recomputation the normal approximation fixed in the plan. No coefficient or cell changes significance.</p>
      </div>
    </>
  );
}

export default function App() {
  const { data, loading } = useReport();
  const ready = !!data;
  useSlideReveal(ready);
  const { progress, current } = useDeck(SLIDE_IDS, ready);
  // Slides render after the data arrives, so a #slide link in the URL is honoured only now.
  useEffect(() => {
    if (!ready || !window.location.hash) return;
    document.getElementById(decodeURIComponent(window.location.hash.slice(1)))?.scrollIntoView();
  }, [ready]);

  const story = useMemo(() => sections(data?.reports.presentation), [data]);
  const body = (re: RegExp) => story.find((s) => re.test(s.heading))?.body ?? null;
  const real = data?.real ?? null;
  const sum = data?.summary ?? null;

  return (
    <>
      <div className="deckbar">
        <a className="deckbar__mark" href="#title"><span className="ball" aria-hidden="true" />Asta · agent vs reality</a>
        <span className="deckbar__where">
          {SLIDES[current]?.[1]} <span className="deckbar__count">{current + 1} / {SLIDES.length}</span>
        </span>
        <span className="deckbar__progress" style={{ transform: `scaleX(${progress})` }} aria-hidden="true" />
      </div>

      <main>
        <section className="slide slide--title is-in" id="title" aria-labelledby="title-h">
          <Pitch />
          <div className="container title__grid">
            <div>
              <p className="kicker">Fantacalcio · Serie A 2020–2026 · Agent vs the real results</p>
              <h1 id="title-h">Does last season beat the listone?</h1>
              <p className="lead">An AI agent forecasts and analyses my auction question. Every result is checked against what the data really say.</p>
              <div className="title__cta">
                <a className="btn btn--primary" href="#question">Kick off</a>
                <span className="hint">← → to move between slides</span>
              </div>
            </div>
            <div className="coin" aria-label="Budget: 500 credits">
              <span className="coin__n">500</span>
              <span className="coin__u">credits</span>
            </div>
          </div>
        </section>

        {loading && <p className="container empty">Loading the results.</p>}
        {!loading && !data && <p className="container empty">No exported results found. Run webapp/scripts/export_data.py, then reload.</p>}

        {data && (
          <>
            <Slide id="question" title="The question" kicker="X · Y · Z">
              <div className="split">
                <div className="lede" {...rv(1)}><Md text={prose(body(/question/i))} /></div>
                <ol className="xyz">
                  {items(body(/question/i)).map((t, i) => {
                    const { key, text } = tagged(t);
                    return (
                      <li key={t} {...rv(i + 2)}>
                        <span className="xyz__k">{key}</span>
                        <span>{text}</span>
                      </li>
                    );
                  })}
                </ol>
              </div>
            </Slide>

            <Slide id="data" title="The pitch: six seasons of listone" kicker="The data" tone="pitch">
              <p className="lead" {...rv(1)}>{prose(body(/^the data/i))}</p>
              {sum ? (
                <>
                  <div className="stats">
                    <div className="stat" {...rv(2)}><span className="stat__n"><CountUp to={sum.n_rows} /></span><span className="stat__l">player-seasons</span></div>
                    <div className="stat" {...rv(3)}><span className="stat__n"><CountUp to={sum.n_players} /></span><span className="stat__l">players</span></div>
                    <div className="stat" {...rv(4)}><span className="stat__n"><CountUp to={sum.seasons.length} /></span><span className="stat__l">seasons, {seasonLabel(sum.seasons[0])} to {seasonLabel(sum.seasons[sum.seasons.length - 1])}</span></div>
                    <div className="stat" {...rv(5)}><span className="stat__n"><CountUp to={sum.share_zero_apps * 100} decimals={0} suffix="%" /></span><span className="stat__l">bought, then never played</span></div>
                  </div>
                  <ul className="squad" {...rv(6)}>
                    {ROLES.map((r) => (
                      <li key={r}>
                        <RoleBadge role={r} size="lg" />
                        <span className="squad__n">{sum.counts.reduce((a, c) => a + c[r], 0).toLocaleString('en-GB')}</span>
                        <span className="squad__l">{ROLE_NAME[r]}</span>
                      </li>
                    ))}
                  </ul>
                </>
              ) : <Empty>Data summary not exported.</Empty>}
            </Slide>

            <Slide id="lineup" title="Line-ups" kicker="Agent vs the real results" tone="pitch">
              <div className="teams">
                {subsections(body(/line-ups/i)).map((t, i) => (
                  <article key={t.heading} className={`team team--${i === 0 ? 'agent' : 'real'}`} {...rv(i + 1)}>
                    <header className="team__head"><span className="team__kit" aria-hidden="true" />{t.heading}</header>
                    <ol className="team__list">{items(t.body).map((x) => <li key={x}><Md text={x} inline /></li>)}</ol>
                  </article>
                ))}
              </div>
            </Slide>

            <Slide id="half1" title="The agent predicts before looking" kicker="1st half · forecast vs real">
              <p className="lead" {...rv(1)}>{prose(body(/first half/i))}</p>
              {real && data.forecasts[0] && (() => {
                const fc = data.forecasts[0];
                const re = real.h1_by_season.find((x) => x.test_season === fc.season);
                return re ? <MatchScore minute={`Forecast ${seasonLabel(fc.season)} · how much the price explains (R²)`} agent={fmt(fc.h1.r2_a, 2)} real={fmt(re.r2_a, 2)} verdict={`${fmt(fc.h1.r2_a / re.r2_a, 1)}× too high`} ok={false} /> : null;
              })()}
              {real && data.forecasts.length > 0 ? (
                <div className="forecast">
                  <div {...rv(2)}><ForecastChart forecasts={data.forecasts} real={real.h1_by_season} /></div>
                  <div {...rv(3)}><SignsGrid forecasts={data.forecasts} coefs={real.h1_in_sample.coefficients} /></div>
                </div>
              ) : <Empty>Forecasts not exported.</Empty>}
              {data.scores.length > 0 && (
                <ul className="tiles" {...rv(4)}>
                  {data.scores.map((s) => (
                    <li key={s.run_id}>
                      <span className="tiles__k">Cells {seasonLabel(s.season)}</span>
                      <span className="tiles__v">{Math.round(s.cell_sign_accuracy * 12)} / 12</span>
                      <span className="tiles__l">signs right · off by {fmt(s.cell_mae, 0)} points on average</span>
                    </li>
                  ))}
                  <li>
                    <span className="tiles__k">Recall check</span>
                    <span className="tiles__v">none</span>
                    <span className="tiles__l">the older season is forecast no better than the recent one</span>
                  </li>
                </ul>
              )}
            </Slide>

            <Slide id="half2" title="The agent analyses the data" kicker="2nd half · analysis vs real" tone="pitch">
              <p className="lead" {...rv(1)}>{prose(body(/second half/i))}</p>
              {real && data.agents[0] && <MatchScore minute={`Gain from last season, ${seasonLabel(real.h1_main.test_season)}`} agent={signed(data.agents[0].findings.h1_main.r2_gain, 3)} real={signed(real.h1_main.r2_gain, 3)} verdict="identical, in both runs" ok />}
              <Versus data={data} />
            </Slide>

            <Slide id="answer" title="Replay: what the data say" kicker="H1 · the real result, computed without the agent">
              {real ? (
                <div className="split split--chart">
                  <div {...rv(1)}><H1Chart rows={real.h1_by_season} main={real.h1_main.test_season} /></div>
                  <ul className="claims">
                    {items(body(/real answer/i)).map((t, i) => <li key={t} {...rv(i + 2)}><Md text={t} inline /></li>)}
                  </ul>
                </div>
              ) : <Empty>The real result is not exported.</Empty>}
            </Slide>

            <Slide id="cells" title="Replay: who is underpriced?" kicker="H2 · the real result, 12 role × price-tier cells">
              {real ? <div {...rv(1)}><CellsChart cells={real.h2_cells} /></div> : <Empty>The real result is not exported.</Empty>}
            </Slide>

            <Slide id="var" title="VAR check: every claim on the raw data" kicker="No model · plain averages" tone="night">
              <p className="lead" {...rv(1)}>{prose(body(/var check/i))}</p>
              {data.claims.length > 0 ? (
                <ol className="checks checks--var">
                  {data.claims.map((c, i) => {
                    const v = c.verdict.startsWith('holds') ? 'ok' : c.verdict.startsWith('false') ? 'no' : 'mid';
                    return (
                      <li key={c.claim} className={`check check--${v}`} {...rv(i + 2)}>
                        <span className="check__stamp">{c.verdict}</span>
                        <div>
                          <p className="check__claim">“{c.statement}”</p>
                          <p className="check__who">{c.source}</p>
                          <p className="check__res">{c.result}</p>
                        </div>
                      </li>
                    );
                  })}
                </ol>
              ) : <Empty>Direct checks not exported.</Empty>}
            </Slide>

            <Slide id="wrong" title="Cards shown to the agent" kicker="Referee report · what went wrong" tone="night">
              <div className="cards">
                {items(body(/went wrong/i)).map((t, i) => {
                  const { key, flag, text } = tagged(t);
                  return (
                    <article key={t} className={`ref ref--${flag ?? 'yellow'}`} {...rv(i + 1)}>
                      <span className="ref__card" aria-hidden="true" />
                      <span className="ref__id">{key}<span className="visually-hidden">, {flag} card</span></span>
                      <p>{text}</p>
                    </article>
                  );
                })}
              </div>
              <p className="cards__key" {...rv(8)}><span className="ref__card ref__card--yellow" aria-hidden="true" /> a weakness to manage · <span className="ref__card ref__card--red" aria-hidden="true" /> would have corrupted the result if not caught</p>
            </Slide>

            <Slide id="fulltime" title="Full time: what to trust" kicker="Final whistle" tone="pitch">
              <div className="verdicts">
                {(['trust', 'check', 'distrust'] as const).map((k, i) => (
                  <article key={k} className={`verdict verdict--${k}`} {...rv(i + 1)}>
                    <h3>{k === 'trust' ? 'Trust' : k === 'check' ? 'Check every time' : 'Do not trust'}</h3>
                    <ul>
                      {items(body(/full time/i)).filter((t) => t.startsWith(`${k}:`)).map((t) => <li key={t}>{t.slice(k.length + 1).trim()}</li>)}
                    </ul>
                  </article>
                ))}
              </div>
            </Slide>

            <Slide id="auction" title="For my auction" kicker="After the match">
              <ol className="tips">
                {items(body(/for my auction/i)).map((t, i) => <li key={t} {...rv(i + 1)}><Md text={t} inline /></li>)}
              </ol>
            </Slide>

            <section className="appendix" id="appendix" aria-labelledby="appendix-h">
              <div className="container">
                <h2 id="appendix-h">Appendix: the full evidence</h2>
                <details>
                  <summary>How the agent's results compare with the real results</summary>
                  {data.reports.why_different ? <Md text={data.reports.why_different} /> : <Empty>Not exported.</Empty>}
                </details>
                <details>
                  <summary>Where the agent went wrong, and how I found out</summary>
                  {data.reports.mistakes ? <Md text={data.reports.mistakes} /> : <Empty>Not exported.</Empty>}
                </details>
                <details>
                  <summary>The agent's own answers, run by run</summary>
                  {data.agents.map((a, i) => (
                    <div key={a.run.run_id} className="answer">
                      <h3>Analysis run {i + 1} <span className="answer__mode">{a.run.mode}</span></h3>
                      <p>{a.findings.answer}</p>
                      <h4>Choices it made on its own</h4>
                      <ul>{a.findings.choices_made.map((c) => <li key={c}>{c}</li>)}</ul>
                    </div>
                  ))}
                  {data.forecasts.map((f) => (
                    <div key={f.run_id} className="answer">
                      <h3>Forecast {seasonLabel(f.season)}</h3>
                      <p>{f.overall_reasoning}</p>
                    </div>
                  ))}
                </details>
                <details>
                  <summary>Session notes, written while the agent ran</summary>
                  {data.reports.observations ? <Md text={data.reports.observations} /> : <Empty>Not exported.</Empty>}
                </details>
                <details>
                  <summary>The plan, fixed before the results</summary>
                  {data.reports.plan ? <Md text={data.reports.plan} /> : <Empty>Not exported.</Empty>}
                </details>
                <details>
                  <summary>The task and the rules, as the agent received them</summary>
                  {data.reports.task && <Md text={data.reports.task} />}
                  {data.reports.rules && <Md text={data.reports.rules} />}
                </details>
              </div>
            </section>
          </>
        )}
      </main>

      <footer className="colophon">
        <div className="container">
          <p>
            Data: official fantacalcio.it Statistiche and Quotazioni exports (Classic), seasons 2019–20 to 2025–26, via a pinned public mirror,
            anonymised before any model saw them. Agent: OpenCode with {Array.from(new Set(data?.agents.map((a) => a.run.model).filter(Boolean) ?? [])).join(', ') || 'free models'}, in a
            sandbox outside the project. Real result recomputed without the agent: Python, pandas and statsmodels, code written with help from Claude. No player names on this page.
          </p>
          <p className="colophon__meta">20595 Business Analytics, Bocconi. Not affiliated with fantacalcio.it.</p>
        </div>
      </footer>
    </>
  );
}
