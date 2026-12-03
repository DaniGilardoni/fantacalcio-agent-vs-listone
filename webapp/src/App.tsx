import { useEffect, useMemo } from 'react';
import type { CSSProperties, ReactNode } from 'react';
import { fmt, int, items, prose, sections, seasonLabel, signed, subsections, useReport } from './data';
import type { Auction, ReportData } from './types';
import { Empty, Md } from './report/Md';
import { CountUp, useDeck, useSlideReveal } from './report/motion';
import { H1Chart } from './report/H1Chart';
import { CellsChart } from './report/CellsChart';
import { ForecastChart } from './report/ForecastChart';
import { SignsGrid } from './report/SignsGrid';
import { SeasonsChart } from './report/SeasonsChart';
import { LuckGauge } from './report/LuckGauge';
import { RoleChart } from './report/RoleChart';
import { ROLES, ROLE_NAME, RoleBadge } from './report/roles';

const SLIDES = [
  ['title', 'Kick-off'],
  ['frame', 'The frame'],
  ['harness', 'The harness'],
  ['question', 'The question'],
  ['data', 'The pitch'],
  ['lineup', 'Line-ups'],
  ['rules', 'The rules'],
  ['matches', 'Three matches'],
  ['decision', 'The decision'],
  ['bets', 'Where the points came from'],
  ['players', 'Player by player'],
  ['play', 'How the agent played'],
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
        <h2 id={`${id}-h`} {...rv(0)}>{title}</h2>
        {kicker && <p className="kicker" {...rv(0)}>{kicker}</p>}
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

/** Big match scoreboard: home (left) against away (right). */
function MatchScore({ minute, home = 'Agent', away = 'Real', agent, real, verdict, ok }: { minute: string; home?: string; away?: string; agent: string; real: string; verdict: string; ok: boolean | null }) {
  const tone = ok === null ? 'match--even' : ok ? 'match--ok' : 'match--miss';
  return (
    <div className={`match ${tone}`} {...rv(1)} aria-label={`${minute}: ${home} ${agent}, ${away} ${real}. ${verdict}`}>
      <span className="match__min">{minute}</span>
      <div className="match__teams" aria-hidden="true">
        <span className="match__team">{home}</span>
        <span className="match__val">{agent}</span>
        <span className="match__sep">|</span>
        <span className="match__val match__val--real">{real}</span>
        <span className="match__team">{away}</span>
      </div>
      <span className="match__verdict">{verdict}</span>
    </div>
  );
}

function Decision({ auction, text }: { auction: Auction; text: string }) {
  const v = auction.result.verdict;
  if (!v) return <Empty>The verdict is not exported.</Empty>;
  const tot = (k: 'agent' | 'listone') => v.seasons.reduce((a, s) => a + s[k], 0);
  const label = v.result === 'draw' ? 'Draw' : v.result === 'agent wins' ? 'Agent wins' : 'Listone wins';
  return (
    <div className="decision">
      <div className="decision__scores">
        <MatchScore minute="Seasons won" home="Agent" away="Listone" agent={String(v.agent_wins)} real={String(v.seasons_compared - v.agent_wins)} verdict="two of three" ok />
        <MatchScore minute="Real points, three seasons" home="Agent" away="Listone" agent={int(tot('agent'))} real={int(tot('listone'))} verdict="within luck" ok={null} />
      </div>
      <div className="decision__luck" {...rv(2)}>
        <h3>More than luck?</h3>
        <LuckGauge gap={v.total_gap} luck={v.typical_random_diff_total} />
        <p>{text}</p>
      </div>
      <div className={`stamp stamp--${v.result === 'draw' ? 'draw' : 'win'}`} {...rv(3)} role="status">
        <span className="stamp__k">Under the plan’s rule</span>
        <span className="stamp__v">{label}</span>
      </div>
    </div>
  );
}

function Bets({ auction }: { auction: Auction }) {
  return (
    <div className="boards boards--3">
      {auction.bets.map((b, i) => (
        <article key={b.season} className="board" {...rv(i + 2)}>
          <header className="board__head">
            <span>{seasonLabel(b.season)}</span>
            <span className="board__mode">{b.shared_players} of 25 shared</span>
          </header>
          <div className="board__score board__score--sm" aria-label={`Players only the agent bought: ${int(b.agent_only_points)} points; only the listone: ${int(b.listone_only_points)} points`}>
            <span className={`board__n ${b.agent_only_points >= b.listone_only_points ? 'board__n--ok' : ''}`}><CountUp to={b.agent_only_points} /></span>
            <span className="board__dash" aria-hidden="true">:</span>
            <span className={`board__n ${b.agent_only_points < b.listone_only_points ? 'board__n--ok' : ''}`}><CountUp to={b.listone_only_points} /></span>
          </div>
          <div className="board__legend"><span>agent only</span><span>listone only</span></div>
          <p className="board__note">{b.agent_only} players each, {int(b.agent_only_cost)} vs {int(b.listone_only_cost)} credits</p>
        </article>
      ))}
    </div>
  );
}

function Players({ auction }: { auction: Auction }) {
  const seasons = auction.result.random.map((r) => r.season);
  return (
    <ul className="tiles tiles--3">
      {seasons.map((s, i) => {
        const a = auction.accuracy.find((x) => x.season === s && x.strategy === 'agent');
        const l = auction.accuracy.find((x) => x.season === s && x.strategy === 'listone');
        const sq = auction.result.summary.find((x) => x.season === s && x.strategy === 'agent');
        if (!a || !l || !sq) return null;
        return (
          <li key={s} {...rv(i + 2)}>
            <span className="tiles__k">{seasonLabel(s)}, {a.players} players</span>
            <span className="tiles__v">{fmt(a.mae, 1)} <small>vs {fmt(l.mae, 1)}</small></span>
            <span className="tiles__l">error per player, agent vs price</span>
            <span className="tiles__sub">Squad: expected <strong>{int(sq.predicted_points)}</strong>, scored <strong>{int(sq.real_points)}</strong></span>
          </li>
        );
      })}
    </ul>
  );
}

const STAMP: Record<string, string> = { ok: 'passed', no: 'broken', mid: 'note' };

/** Round 1 (the previous question), kept as evidence in the appendix. */
function Round1({ data, body }: { data: ReportData; body: (re: RegExp) => string | null }) {
  const real = data.real;
  const same = data.agents.length > 1 && data.agents.every((a) => JSON.stringify(a.findings.h2_cells) === JSON.stringify(data.agents[0].findings.h2_cells));
  return (
    <div className="round1">
      <Md text={prose(body(/^round 1: the question/i))} />
      <h3>Forecast before looking</h3>
      <p>{prose(body(/^round 1: first half/i))}</p>
      {real && data.forecasts.length > 0 ? (
        <div className="forecast">
          <ForecastChart forecasts={data.forecasts} real={real.h1_by_season} />
          <SignsGrid forecasts={data.forecasts} coefs={real.h1_in_sample.coefficients} />
        </div>
      ) : <Empty>Forecasts not exported.</Empty>}
      <h3>Analysis with the data</h3>
      <p>{prose(body(/^round 1: second half/i))}</p>
      <ul>
        {data.agents.map((a, i) => {
          const s = data.compSummary.find((c) => c.run_id === a.run.run_id);
          return <li key={a.run.run_id}>Run {i + 1} ({a.run.mode}): {s?.status.match ?? 0} of {s?.n_total ?? 0} numbers identical to the real result, {s?.status.differs ?? 0} differ (p-values and intervals only); gain {signed(a.findings.h1_main.r2_gain, 3)}.</li>;
        })}
      </ul>
      {same && <p>The two runs produced the same numbers to the last digit.</p>}
      <h3>The real answer</h3>
      {real ? (
        <div className="split split--chart">
          <H1Chart rows={real.h1_by_season} main={real.h1_main.test_season} />
          <ul className="claims">{items(body(/^round 1: the real answer/i)).map((t) => <li key={t}><Md text={t} inline /></li>)}</ul>
        </div>
      ) : <Empty>The real result is not exported.</Empty>}
      {real && <CellsChart cells={real.h2_cells} />}
      <h3>VAR check on the raw files</h3>
      <p>{prose(body(/^round 1: var check/i))}</p>
      <ul>{data.claims.map((c) => <li key={c.claim}><strong>{c.verdict}</strong>: “{c.statement}” ({c.source}). {c.result}</li>)}</ul>
      <h3>Cards</h3>
      <ul>{items(body(/^round 1: what went wrong/i)).map((t) => <li key={t}>{t}</li>)}</ul>
    </div>
  );
}

const HARNESS_LABEL: Record<string, string> = { context: 'Context window', model: 'The model', tools: 'Tool calls', plan: 'Plan, then Build', sandbox: 'Sandbox' };

/** The harness loop: context -> model -> tool calls, whose results go back into the context; then the guard rails. */
function Harness({ parts }: { parts: string[] }) {
  const get = (k: string) => parts.find((p) => p.startsWith(`${k}:`))?.slice(k.length + 1).trim() ?? '';
  return (
    <>
      <div className="loop" {...rv(2)}>
        {(['context', 'model', 'tools'] as const).map((k, i) => (
          <div key={k} className={`loop__box loop__box--${k}`}>
            <span className="loop__n" aria-hidden="true">{i + 1}</span>
            <h3>{HARNESS_LABEL[k]}</h3>
            <p>{get(k)}</p>
          </div>
        ))}
        <p className="loop__back">Every result goes back into the context, step after step.</p>
      </div>
      <ul className="rails" {...rv(3)}>
        {(['plan', 'sandbox'] as const).map((k) => (
          <li key={k}><strong>{HARNESS_LABEL[k]}</strong> {get(k)}</li>
        ))}
      </ul>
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
  const sum = data?.summary ?? null;
  const auction = data?.auction ?? null;

  return (
    <>
      <div className="deckbar">
        <a className="deckbar__mark" href="#title"><span className="ball" aria-hidden="true" />Asta: agent vs listone</a>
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
              <h1 id="title-h">Can an AI agent buy a better squad than the listone?</h1>
              <p className="lead">An AI agent with a plan picks my squad. The real season keeps the score.</p>
              <div className="title__cta">
                <a className="btn btn--primary" href="#question">Kick off</a>
                <span className="hint">Serie A 2023/24 to 2025/26. Arrow keys move.</span>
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
            <Slide id="frame" title="Why an AI agent" kicker="The frame of the project" tone="pitch">
              <p className="lead" {...rv(1)}>{prose(body(/^the frame/i))}</p>
              <ol className="steps">
                {items(body(/^the frame/i)).map((t, i) => <li key={t} {...rv(i + 2)}><Md text={t} inline /></li>)}
              </ol>
            </Slide>

            <Slide id="harness" title="How the agent works" kicker="The harness: it thinks, OpenCode acts">
              <p className="lead" {...rv(1)}>{prose(body(/^the harness/i))}</p>
              <Harness parts={items(body(/^the harness/i))} />
            </Slide>

            <Slide id="question" title="The question" kicker="The plan I gave the agent: X, Y and Z">
              <div className="split">
                <div className="lede" {...rv(1)}><Md text={prose(body(/^the question/i))} /></div>
                <ol className="xyz">
                  {items(body(/^the question/i)).map((t, i) => {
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

            <Slide id="data" title="The pitch: six seasons of listone" kicker="What the agent could see" tone="pitch">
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

            <Slide id="lineup" title="Line-ups" kicker="The agent against the market price" tone="pitch">
              <div className="teams">
                {subsections(body(/^line-ups/i)).map((t, i) => (
                  <article key={t.heading} className={`team team--${i === 0 ? 'agent' : 'real'}`} {...rv(i + 1)}>
                    <header className="team__head"><span className="team__kit" aria-hidden="true" />{t.heading}</header>
                    <ol className="team__list">{items(t.body).map((x) => <li key={x}><Md text={x} inline /></li>)}</ol>
                  </article>
                ))}
              </div>
            </Slide>

            <Slide id="rules" title="The rules of the match" kicker="Fixed in the plan before any run">
              <ol className="steps">
                {items(body(/^the rules/i)).map((t, i) => <li key={t} {...rv(i + 1)}><Md text={t} inline /></li>)}
              </ol>
            </Slide>

            <Slide id="matches" title="Three seasons, three matches" kicker="Real points of each squad" tone="pitch">
              {auction ? (
                <>
                  <div {...rv(2)}><SeasonsChart squads={auction.result.summary} random={auction.result.random} /></div>
                </>
              ) : <Empty>The auction results are not exported.</Empty>}
            </Slide>

            <Slide id="decision" title="The referee’s decision" kicker="Agent vs the real results: seasons, total, luck">
              {auction ? <Decision auction={auction} text={prose(body(/^the decision/i))} /> : <Empty>The auction results are not exported.</Empty>}
            </Slide>

            <Slide id="bets" title="Where the points came from" kicker="Where the agent found points">
              <div className="lead" {...rv(1)}><Md text={prose(body(/^where the points/i))} /></div>
              {auction ? (
                <>
                  <Bets auction={auction} />
                  <div {...rv(5)}><RoleChart rows={auction.byRole.filter((r) => r.strategy !== 'hindsight')} /></div>
                </>
              ) : <Empty>The auction results are not exported.</Empty>}
            </Slide>

            <Slide id="players" title="Player by player" kicker="Every player it valued, against the real season" tone="pitch">
              <div className="lead" {...rv(1)}><Md text={prose(body(/^player by player/i))} /></div>
              {auction ? <Players auction={auction} /> : <Empty>The auction results are not exported.</Empty>}
            </Slide>

            <Slide id="play" title="How the agent played" kicker="The agent at work, one fresh session per season">
              <div className="teams teams--3">
                {subsections(body(/^how the agent played/i)).map((t, i) => (
                  <article key={t.heading} className="team team--agent" {...rv(i + 1)}>
                    <header className="team__head"><span className="team__kit" aria-hidden="true" />{t.heading}</header>
                    <ol className="team__list">{items(t.body).map((x) => <li key={x}><Md text={x} inline /></li>)}</ol>
                  </article>
                ))}
              </div>
            </Slide>

            <Slide id="var" title="VAR check: was the match clean?" kicker="Verification: its output tested, not accepted" tone="night">
              <ol className="checks checks--var">
                {items(body(/^var check/i)).map((t, i) => {
                  const m = t.match(/^(ok|no|mid):\s*(.*)$/);
                  const v = m?.[1] ?? 'mid';
                  return (
                    <li key={t} className={`check check--${v}`} {...rv(i + 2)}>
                      <span className="check__stamp">{STAMP[v]}</span>
                      <div><p className="check__claim">{m?.[2] ?? t}</p></div>
                    </li>
                  );
                })}
              </ol>
            </Slide>

            <Slide id="wrong" title="Cards" kicker="Reflection: what went wrong, and why" tone="night">
              <div className="cards">
                {items(body(/^what went wrong/i)).map((t, i) => {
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
              <ul className="cards__key" {...rv(8)}>
                <li><span className="ref__card ref__card--yellow" aria-hidden="true" />Yellow: weakness</li>
                <li><span className="ref__card ref__card--red" aria-hidden="true" />Red: would have changed the result</li>
                <li>M agent, R me</li>
              </ul>
            </Slide>

            <Slide id="fulltime" title="Full time: what to trust" kicker="Relying on the agent next time" tone="pitch">
              <div className="verdicts">
                {(['trust', 'check', 'distrust'] as const).map((k, i) => (
                  <article key={k} className={`verdict verdict--${k}`} {...rv(i + 1)}>
                    <h3>{k === 'trust' ? 'Trust' : k === 'check' ? 'Check every time' : 'Do not trust'}</h3>
                    <ul>
                      {items(body(/^full time/i)).filter((t) => t.startsWith(`${k}:`)).map((t) => <li key={t}>{t.slice(k.length + 1).trim()}</li>)}
                    </ul>
                  </article>
                ))}
              </div>
            </Slide>

            <Slide id="auction" title="For my auction" kicker="What I take to my auction">
              <ol className="tips">
                {items(body(/^for my auction/i)).map((t, i) => <li key={t} {...rv(i + 1)}><Md text={t} inline /></li>)}
              </ol>
            </Slide>

            <section className="appendix" id="appendix" aria-labelledby="appendix-h">
              <div className="container">
                <h2 id="appendix-h">Appendix: the full evidence</h2>
                <details>
                  <summary>How the agent built its values, season by season</summary>
                  {auction && auction.runs.length > 0 ? auction.runs.map((r) => (
                    <div key={r.run_id} className="answer">
                      <h3>{seasonLabel(r.season)} <span className="answer__mode">{r.model}, {r.coverage?.predicted ?? 'n/a'} of {r.coverage?.auction_players ?? 'n/a'} players valued</span></h3>
                      <p>{r.method}</p>
                      <h4>Choices it made on its own</h4>
                      <ul>{r.choices_made.map((c) => <li key={c}>{c}</li>)}</ul>
                    </div>
                  )) : <Empty>Not exported.</Empty>}
                </details>
                <details>
                  <summary>How the agent’s results compare with the real results</summary>
                  {data.reports.why_different ? <Md text={data.reports.why_different} /> : <Empty>Not exported.</Empty>}
                </details>
                <details>
                  <summary>Where the agent went wrong, and how I found out</summary>
                  {data.reports.mistakes ? <Md text={data.reports.mistakes} /> : <Empty>Not exported.</Empty>}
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
                <h2 className="appendix__sub">Round 1: the first question</h2>
                <details>
                  <summary>Round 1 in one page: forecast, analysis, real answer, cards</summary>
                  <Round1 data={data} body={body} />
                </details>
                <details>
                  <summary>Round 1: the agent’s own answers, run by run</summary>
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
                  <summary>Round 1: the plan and the task</summary>
                  {data.reports.plan_round1 ? <Md text={data.reports.plan_round1} /> : <Empty>Not exported.</Empty>}
                  {data.reports.task_round1 && <Md text={data.reports.task_round1} />}
                </details>
              </div>
            </section>
          </>
        )}
      </main>

      <footer className="colophon">
        <div className="container">
          <p>
            Data: official fantacalcio.it Statistiche and Quotazioni exports (Classic), seasons 2019/20 to 2025/26, via a pinned public mirror,
            anonymised before any model saw them. Agent: OpenCode with {Array.from(new Set(auction?.runs.map((r) => r.model).filter(Boolean) ?? [])).join(', ') || 'free models'}, in a
            sandbox outside the project. Squads built and scored without the agent: Python, pandas and SciPy, code written with help from Claude. No player names or codes on this page.
          </p>
          <p className="colophon__meta">20595 Business Analytics, Bocconi. Not affiliated with fantacalcio.it.</p>
        </div>
      </footer>
    </>
  );
}
