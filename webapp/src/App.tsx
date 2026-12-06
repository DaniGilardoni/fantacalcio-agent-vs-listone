import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import type { CSSProperties, ReactNode } from 'react';
import { fmt, int, items, prose, sections, seasonLabel, signed, subsections, useReport } from './data';
import type { Auction } from './types';
import { Empty, Md } from './report/Md';
import { CountUp, useDeck, useReveal } from './report/motion';
import { SeasonsChart } from './report/SeasonsChart';
import { LuckGauge } from './report/LuckGauge';
import { RoleChart } from './report/RoleChart';
import { ROLES, ROLE_NAME, RoleBadge } from './report/roles';
import { SideMenu } from './report/SideMenu';
import { CallVerdict, Tabs, YourCall, useCall, useCycle } from './report/interactive';
import type { Call } from './report/interactive';

/** The page's chapters: [id, nav label, group]. */
const CHAPTERS = [
  ['title', 'Kick-off', 'Before the match'],
  ['game', 'The game', 'Before the match'],
  ['matchup', 'The matchup', 'Before the match'],
  ['agent', 'The agent', 'Before the match'],
  ['call', 'Your call', 'Before the match'],
  ['result', 'The result', 'The match'],
  ['breakdown', 'Inside the score', 'The match'],
  ['review', 'Post-match', 'After the match'],
  ['takeaways', 'Takeaways', 'After the match'],
  ['next', 'Next challenge', 'After the match'],
  ['appendix', 'Evidence', 'Evidence'],
] as const;
const CHAPTER_IDS = CHAPTERS.map(([id]) => id);

/** Each block that should arrive as it scrolls in gets data-rv and an index for its stagger delay. */
const rv = (i: number): { 'data-rv': string; style: CSSProperties } => ({ 'data-rv': '', style: { '--i': i } as CSSProperties });

type Tone = 'paper' | 'paper2' | 'pitch' | 'night';

function Chapter({ id, n, eyebrow, title, intro, tone = 'paper', children }: { id: string; n: number; eyebrow: ReactNode; title: ReactNode; intro?: ReactNode; tone?: Tone; children: ReactNode }) {
  return (
    <section className={`sect sect--${tone}`} id={id} aria-labelledby={`${id}-h`}>
      <div className="container">
        <header className="sect__head" {...rv(0)}>
          <div className="sect__title">
            <span className="sect__n" aria-hidden="true">{String(n).padStart(2, '0')}</span>
            <h2 id={`${id}-h`}>{title}</h2>
            <p className="sect__deck">{eyebrow}</p>
          </div>
          {intro && <div className="sect__intro">{intro}</div>}
        </header>
        {children}
      </div>
    </section>
  );
}

/** Heading text: "*word*" set roman, one style per head. */
const plain = (s: string): string => s.replace(/\*([^*]+)\*/g, '$1');

/** "*word*" → <em>word</em>, for plain-text spots that do not go through Md. */
const emph = (s: string): ReactNode => s.split(/\*([^*]+)\*/).map((p, i) => (i % 2 ? <em key={i}>{p}</em> : p));

/** "X: text" → { key: "X", text } ; "M01 [yellow]: text" → { key: "M01", flag: "yellow", text } */
const tagged = (s: string) => {
  const m = s.match(/^([A-Z]\d*)\s*(?:\[(\w+)\])?:\s*(.*)$/);
  return m ? { key: m[1], flag: m[2] ?? null, text: m[3] } : { key: null, flag: null, text: s };
};

/** "**Head:** rest" → { head, rest } for cards with a title line. */
const headed = (s: string) => {
  const m = s.match(/^\*\*(.+?):?\*\*:?\s*(.*)$/);
  const cap = (t: string) => t.charAt(0).toUpperCase() + t.slice(1);
  return m ? { head: m[1].replace(/:$/, ''), rest: cap(m[2]) } : { head: null, rest: s };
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
    <div className={`match ${tone}`} aria-label={`${minute}: ${home} ${agent}, ${away} ${real}. ${verdict}`}>
      <span className="match__min">{minute}</span>
      <div className="match__teams" aria-hidden="true">
        <span className="match__team">{home}</span>
        <span className="match__val">{agent}</span>
        <span className="match__sep">|</span>
        <span className="match__val match__val--real">{real}</span>
        <span className="match__team">{away === 'Listone' ? <em>Listone</em> : away}</span>
      </div>
      <span className="match__verdict">{verdict}</span>
    </div>
  );
}

function Decision({ auction, text, call, onReset }: { auction: Auction; text: string; call: Call | null; onReset: () => void }) {
  const v = auction.result.verdict;
  if (!v) return <Empty>The verdict is not exported.</Empty>;
  const tot = (k: 'agent' | 'listone') => v.seasons.reduce((a, s) => a + s[k], 0);
  const truth: Call = v.result === 'draw' ? 'draw' : v.result === 'agent wins' ? 'agent' : 'listone';
  const label = truth === 'draw' ? 'Draw' : truth === 'agent' ? 'Agent wins' : 'Listone wins';
  return (
    <div className="decision">
      <div className="decision__scores" {...rv(1)}>
        <MatchScore minute="Seasons won" home="Agent" away="Listone" agent={String(v.agent_wins)} real={String(v.seasons_compared - v.agent_wins)} verdict="two of three" ok />
        <MatchScore minute="Real points, three seasons" home="Agent" away="Listone" agent={fmt(tot('agent'), 2)} real={fmt(tot('listone'), 2)} verdict="draw under the rule" ok={null} />
      </div>
      <div className="decision__luck" {...rv(2)}>
        <h3>The project's draw threshold</h3>
        <LuckGauge gap={v.total_gap} luck={v.typical_random_diff_total} />
        <p>{emph(text)}</p>
      </div>
      <div className="decision__end" {...rv(3)}>
        <div className={`stamp stamp--${truth === 'draw' ? 'draw' : 'win'}`} role="status">
          <span className="stamp__k">Under the plan’s rule</span>
          <span className="stamp__v">{label}</span>
        </div>
        <CallVerdict call={call} truth={truth} onReset={onReset} />
      </div>
    </div>
  );
}

/** One season at a time: the players only one squad bought, and how close the guesses were. */
function SeasonBreakdown({ auction }: { auction: Auction }) {
  // bets.csv also holds the 2025/26 replication (A4), which is not scored: keep the first, scored run of each season.
  const scored = auction.bets.filter((b, i, all) => all.findIndex((x) => x.season === b.season) === i);
  return (
    <Tabs
      label="Season"
      tabs={scored.map((b) => {
        const gap = b.agent_only_points - b.listone_only_points;
        const win = gap >= 0;
        const a = auction.accuracy.find((x) => x.season === b.season && x.strategy === 'agent');
        const l = auction.accuracy.find((x) => x.season === b.season && x.strategy === 'listone');
        const sq = auction.result.summary.find((x) => x.season === b.season && x.strategy === 'agent');
        return {
          id: b.season,
          label: <><span>{seasonLabel(b.season)}</span><span className={`tabs__badge tabs__badge--${win ? 'win' : 'loss'}`}>{signed(gap, 0)}</span></>,
          panel: (
            <div className="season">
              <article className="bet">
                <header className="bet__head">
                  <span className="bet__season">The bets</span>
                  <span className="bet__shared">{b.shared_players} of 25 players in both squads cancel out</span>
                </header>
                <div className="duel" aria-hidden="true">
                  <span className="duel__bar duel__bar--b" style={{ flexGrow: b.agent_only_points }} />
                  <span className="duel__bar duel__bar--a" style={{ flexGrow: b.listone_only_points }} />
                </div>
                <dl className="bet__rows">
                  <div className="bet__row">
                    <dt><i className="dot dot--b" /> Only the agent bought</dt>
                    <dd><span className="bet__meta">{b.agent_only} players, {int(b.agent_only_cost)} credits</span><span className="bet__pts">{int(b.agent_only_points)}</span></dd>
                  </div>
                  <div className="bet__row">
                    <dt><i className="dot dot--a" /> Only the <em>listone</em> bought</dt>
                    <dd><span className="bet__meta">{b.listone_only} players, {int(b.listone_only_cost)} credits</span><span className="bet__pts">{int(b.listone_only_points)}</span></dd>
                  </div>
                </dl>
                <p className={`bet__gap bet__gap--${win ? 'win' : 'loss'}`}>
                  <span className="bet__gapn">{signed(gap, 0)}</span>
                  <span>{win ? 'agent wins the season' : 'agent loses the season'}</span>
                </p>
              </article>
              {a && l && sq ? (
                <article className="acc">
                  <span className="tiles__k">Player by player, {a.players} players</span>
                  <span className="tiles__l">Average miss per player, in points</span>
                  <div className="acc__bars">
                    {[['Agent', a.mae, 'b'], ['Price only', l.mae, 'a']].map(([name, v, s]) => (
                      <div key={name as string} className="acc__row">
                        <span>{name}</span>
                        <span className="acc__track"><span className={`acc__fill acc__fill--${s}`} style={{ width: `${((v as number) / Math.max(a.mae, l.mae)) * 100}%` }} /></span>
                        <strong>{fmt(v as number, 1)}</strong>
                      </div>
                    ))}
                  </div>
                  <span className={`tiles__d tiles__d--${a.mae <= l.mae ? 'win' : 'loss'}`}>agent {fmt(Math.abs(l.mae - a.mae), 1)} points {a.mae <= l.mae ? 'closer' : 'further'}</span>
                  <span className="tiles__sub">Its own squad: expected <strong>{int(sq.predicted_points)}</strong>, scored <strong>{int(sq.real_points)}</strong> (overrated by {int(sq.predicted_points - sq.real_points)})</span>
                </article>
              ) : <Empty>Accuracy not exported.</Empty>}
            </div>
          ),
        };
      })}
    />
  );
}

const STAMP: Record<string, string> = { ok: 'passed', no: 'broken', mid: 'note' };

const HARNESS_LABEL: Record<string, string> = { context: 'What it reads', model: 'The model decides', tools: 'OpenCode acts', sandbox: 'Sandbox' };

/** The harness loop: context -> model -> tool calls, whose results go back into the context. The steps light up in turn. */
function Harness({ parts }: { parts: string[] }) {
  const get = (k: string) => parts.find((p) => p.startsWith(`${k}:`))?.slice(k.length + 1).trim() ?? '';
  const { ref, on, pick, bind } = useCycle(3);
  return (
    <div className="harness">
      <div className="loop" ref={ref} {...bind}>
        {(['context', 'model', 'tools'] as const).map((k, i) => (
          <button key={k} type="button" className={`loop__box loop__box--${k}${on === i ? ' is-on' : ''}`} aria-pressed={on === i} onClick={() => pick(i)}>
            <span className="loop__n" aria-hidden="true">{i + 1}</span>
            <span className="loop__h">{HARNESS_LABEL[k]}</span>
            <span className="loop__p">{get(k)}</span>
          </button>
        ))}
        <p className="loop__back"><span className="loop__arrow" aria-hidden="true">↺</span> The output of each step goes back into what it reads; the loop repeats until the task is done.</p>
      </div>
      <p className="rail"><strong>{HARNESS_LABEL.sandbox}</strong> {get('sandbox')}</p>
    </div>
  );
}

export default function App() {
  const { data, loading } = useReport();
  const ready = !!data;
  useReveal(ready);
  const { progress, current } = useDeck(CHAPTER_IDS, ready);
  const [call, setCall] = useCall();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuBtn = useRef<HTMLButtonElement>(null);
  const closeMenu = useCallback(() => {
    setMenuOpen(false);
    menuBtn.current?.focus({ preventScroll: true });
  }, []);
  // M toggles the contents drawer.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.altKey || e.ctrlKey || e.metaKey || (e.key !== 'm' && e.key !== 'M')) return;
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes((e.target as HTMLElement).tagName)) return;
      setMenuOpen((o) => !o);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);
  // Chapters render after the data arrives, so a #chapter link in the URL is honoured only now.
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
      <header className="topnav">
        <div className="topnav__in">
          <button ref={menuBtn} type="button" className="topnav__menu" aria-expanded={menuOpen} aria-controls="sidemenu" onClick={() => setMenuOpen((o) => !o)}>
            <span className="burger" aria-hidden="true"><span /><span /><span /></span>
            <span className="visually-hidden">Contents</span>
          </button>
          <a className="topnav__mark" href="#title"><span className="ball" aria-hidden="true" />Asta: agent vs <em>listone</em></a>
          <nav className="topnav__links" aria-label="Chapters">
            {CHAPTERS.slice(1).map(([id, label], i) => (
              <a key={id} href={`#${id}`} className={current === i + 1 ? 'is-current' : undefined} aria-current={current === i + 1 ? 'location' : undefined}>{label}</a>
            ))}
          </nav>
        </div>
        <span className="topnav__progress" style={{ transform: `scaleX(${progress})` }} aria-hidden="true" />
      </header>
      <SideMenu items={ready ? CHAPTERS : CHAPTERS.slice(0, 1)} current={current} open={menuOpen} onClose={closeMenu} />

      <main>
        <section className="hero" id="title" aria-labelledby="title-h">
          <Pitch />
          <div className="container hero__grid">
            <div className="hero__copy">
              <h1 id="title-h">Can an AI agent buy a better squad than the listone?</h1>
              <p className="lead">An AI agent with a plan picks my squad. The real season keeps the score.</p>
              <ul className="hero__facts">
                <li><strong>3</strong> seasons</li>
                <li><strong>25</strong> players a squad</li>
                <li><strong>1,000</strong> random squads as referee</li>
              </ul>
              <p className="hero__meta">Serie A, 2023/24 to 2025/26: a Fantacalcio experiment</p>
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
            <Chapter id="game" n={1} eyebrow={<>Fantacalcio, the auction and the <em>listone</em></>} title="The game" intro={<p className="lead">{prose(body(/^the game/i))}</p>}>
              <ul className="facts">
                {items(body(/^the game/i)).map((t, i) => {
                  const { head, rest } = headed(t);
                  return (
                    <li key={t} className="fact" {...rv(i + 1)}>
                      {head && <h3>{plain(head)}</h3>}
                      <div className="fact__body"><Md text={rest} inline /></div>
                    </li>
                  );
                })}
              </ul>
              <div className="frame" {...rv(5)}>
                <div className="frame__copy">
                  <h3>Why an AI agent</h3>
                  <p>{prose(body(/^the frame/i))}</p>
                </div>
                <ol className="flow">
                  {items(body(/^the frame/i)).map((t) => {
                    const { head, rest } = headed(t);
                    return <li key={t}><strong>{head ? plain(head) : null}</strong><Md text={rest} inline /></li>;
                  })}
                </ol>
              </div>
            </Chapter>

            <Chapter id="matchup" n={2} tone="pitch" eyebrow="The plan I gave the agent" title="The matchup" intro={<blockquote className="lede"><Md text={prose(body(/^the question/i))} /></blockquote>}>
              <div className="versus" {...rv(1)}>
                {subsections(body(/^line-ups/i)).map((t, i) => (
                  <article key={t.heading} className={`team team--${i === 0 ? 'agent' : 'real'}`}>
                    <header className="team__head"><span className="team__kit" aria-hidden="true" />{plain(t.heading)}</header>
                    <ol className="team__list">{items(t.body).map((x) => <li key={x}><Md text={x} inline /></li>)}</ol>
                  </article>
                ))}
                <span className="versus__vs" aria-hidden="true">VS</span>
              </div>
              <div className="split split--xyz">
                <ol className="xyz" {...rv(2)}>
                  {items(body(/^the question/i)).map((t) => {
                    const { key, text } = tagged(t);
                    return (
                      <li key={t}>
                        <span className="xyz__k">{key}</span>
                        <span><Md text={text} inline /></span>
                      </li>
                    );
                  })}
                </ol>
                <div className="rules" {...rv(3)}>
                  <h3>The rules, fixed before any run</h3>
                  <ul>
                    {items(body(/^the rules/i)).map((t) => <li key={t}><Md text={t} inline /></li>)}
                  </ul>
                </div>
              </div>
            </Chapter>

            <Chapter id="agent" n={3} eyebrow="The harness and the data" title="Meet the agent" intro={<p className="lead">{prose(body(/^the harness/i))}</p>}>
              <div {...rv(1)}><Harness parts={items(body(/^the harness/i))} /></div>
              <div className="pitchband" {...rv(2)}>
                <h3>The full dataset: six seasons of listone</h3>
                <p>{prose(body(/^the data/i))}</p>
                {sum ? (
                  <>
                    <div className="stats">
                      <div className="stat"><span className="stat__n"><CountUp to={sum.n_rows} /></span><span className="stat__l">player-seasons</span></div>
                      <div className="stat"><span className="stat__n"><CountUp to={sum.n_players} /></span><span className="stat__l">players</span></div>
                      <div className="stat"><span className="stat__n"><CountUp to={sum.seasons.length} /></span><span className="stat__l">seasons, {seasonLabel(sum.seasons[0])} to {seasonLabel(sum.seasons[sum.seasons.length - 1])}</span></div>
                      <div className="stat"><span className="stat__n"><CountUp to={sum.share_zero_apps * 100} decimals={0} suffix="%" /></span><span className="stat__l">eligible rows with no voted appearances</span></div>
                    </div>
                    <ul className="squad">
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
              </div>
            </Chapter>

            <Chapter id="call" n={4} tone="paper2" eyebrow="Before kick-off" title="My expectation, your call">
              <div className="split split--call">
                <ol className="expect" {...rv(1)}>
                  {prose(body(/^the expectation/i)).split(/\n\s*\n/).map((t) => <li key={t}><Md text={t} inline /></li>)}
                </ol>
                <div className="call__wrap" {...rv(2)}><YourCall call={call} onCall={setCall} /></div>
              </div>
            </Chapter>

            <Chapter id="result" n={5} tone="pitch" eyebrow="Real points of each squad" title="The result" intro={<p className="lead">The agent won two seasons of three. Its total lead falls below the project's draw threshold; a squad-level advantage was not established.</p>}>
              {auction ? (
                <>
                  <div {...rv(1)}><SeasonsChart squads={auction.result.summary} random={auction.result.random} /></div>
                  <Decision auction={auction} text={prose(body(/^the decision/i))} call={call} onReset={() => setCall(null)} />
                </>
              ) : <Empty>The auction results are not exported.</Empty>}
            </Chapter>

            <Chapter id="breakdown" n={6} eyebrow="Where the points came from" title="Inside the score" intro={<div className="lead"><Md text={prose(body(/^where the points/i))} /></div>}>
              {auction ? (
                <>
                  <div {...rv(1)}><SeasonBreakdown auction={auction} /></div>
                  <div className="split split--role">
                    <div {...rv(2)}>
                      <h3 className="minihead">By role</h3>
                      <div className="lead lead--sm"><Md text={prose(body(/^by role/i))} /></div>
                    </div>
                    <div {...rv(3)}><RoleChart rows={auction.byRole.filter((r) => r.strategy === 'agent' || r.strategy === 'listone')} /></div>
                  </div>
                  <div className="note" {...rv(4)}>
                    <h3 className="minihead">Player by player</h3>
                    <Md text={prose(body(/^player by player/i))} />
                  </div>
                </>
              ) : <Empty>The auction results are not exported.</Empty>}
            </Chapter>

            <Chapter id="review" n={7} tone="night" eyebrow="How it played, what was checked, what went wrong" title="Post-match review">
              <div {...rv(1)}>
                <Tabs
                  label="Post-match review"
                  tone="dark"
                  tabs={[
                    {
                      id: 'play',
                      label: 'How it played',
                      panel: (
                        <>
                          <p className="lead">{prose(body(/^how the agent played/i)?.split(/^### /m)[0] ?? null)}</p>
                          <div className="teams teams--3">
                            {subsections(body(/^how the agent played/i)).map((t) => (
                              <article key={t.heading} className="team team--agent">
                                <header className="team__head"><span className="team__kit" aria-hidden="true" />{plain(t.heading)}</header>
                                <ol className="team__list">{items(t.body).map((x) => <li key={x}><Md text={x} inline /></li>)}</ol>
                              </article>
                            ))}
                          </div>
                        </>
                      ),
                    },
                    {
                      id: 'var',
                      label: <>VAR check <span className="tabs__badge">{items(body(/^var check/i)).length}</span></>,
                      panel: (
                        <>
                          <p className="lead">{prose(body(/^var check/i))}</p>
                          <ol className="checks checks--var">
                            {items(body(/^var check/i)).map((t, i) => {
                              const m = t.match(/^(ok|no|mid):\s*(.*)$/);
                              const v = m?.[1] ?? 'mid';
                              return (
                                <li key={t} className={`check check--${v}`} style={{ '--i': i } as CSSProperties}>
                                  <span className="check__stamp">{STAMP[v]}</span>
                                  <div className="check__claim"><Md text={m?.[2] ?? t} inline /></div>
                                </li>
                              );
                            })}
                          </ol>
                        </>
                      ),
                    },
                    {
                      id: 'cards',
                      label: <>Cards <span className="tabs__badge">{items(body(/^what went wrong/i)).length}</span></>,
                      panel: (
                        <>
                          <div className="cards">
                            {items(body(/^what went wrong/i)).map((t, i) => {
                              const { key, flag, text } = tagged(t);
                              return (
                                <article key={t} className={`ref ref--${flag ?? 'yellow'}`} style={{ '--i': i } as CSSProperties}>
                                  <span className="ref__card" aria-hidden="true" />
                                  <span className="ref__id">{key}<span className="visually-hidden">, {flag} card</span></span>
                                  <Md text={text} inline />
                                </article>
                              );
                            })}
                          </div>
                          <ul className="cards__key">
                            <li><span className="ref__card ref__card--yellow" aria-hidden="true" />Yellow: weakness</li>
                          </ul>
                        </>
                      ),
                    },
                  ]}
                />
              </div>
            </Chapter>

            <Chapter id="takeaways" n={8} tone="paper" eyebrow="What to trust, and what I take to my auction" title="Full time" intro={<p className="lead">{prose(body(/^full time/i))}</p>}>
              <div className="verdicts">
                {(['trust', 'check', 'distrust'] as const).map((k, i) => (
                  <article key={k} className={`verdict verdict--${k}`} {...rv(i + 1)}>
                    <h3>{k === 'trust' ? 'Trust' : k === 'check' ? 'Check every time' : 'Do not trust'}</h3>
                    <ul>
                      {items(body(/^full time/i)).filter((t) => t.startsWith(`${k}:`)).map((t) => <li key={t}><Md text={t.slice(k.length + 1).trim()} inline /></li>)}
                    </ul>
                  </article>
                ))}
              </div>
              <div className="cheat" {...rv(4)}>
                <div className="cheat__head">
                  <h3>For my auction</h3>
                  <p>{prose(body(/^for my auction/i))}</p>
                </div>
                <ol className="tips">
                  {items(body(/^for my auction/i)).map((t) => <li key={t}><Md text={t} inline /></li>)}
                </ol>
              </div>
            </Chapter>

            <Chapter id="next" n={9} tone="pitch" eyebrow="What to fix, and the real test" title="Next challenge" intro={<p className="lead">{prose(body(/^next challenge/i))}</p>}>
              <ol className="challenge">
                {items(body(/^next challenge/i)).map((t, i) => {
                  const m = t.match(/^\*\*(.+?):\*\*\s*(.*)$/);
                  return (
                    <li key={t} className="challenge__card" {...rv(i + 1)}>
                      <span className="challenge__n" aria-hidden="true">{i + 1}</span>
                      <h3>{m ? emph(m[1]) : null}</h3>
                      <Md text={m ? m[2] : t} inline />
                    </li>
                  );
                })}
              </ol>
              <div className="finale" {...rv(4)}>
                <span className="finale__k">After these fixes</span>
                <h3>The real test</h3>
                <Md text={prose(body(/^the real test/i))} />
              </div>
            </Chapter>

            <section className="appendix" id="appendix" aria-labelledby="appendix-h">
              <div className="container">
                <h2 id="appendix-h">Appendix: the full evidence</h2>
                <p className="appendix__intro">Every chapter above comes from these files. Open one to read it in full.</p>

                <h3 className="appendix__group">The setup</h3>
                <details>
                  <summary>The plan <span className="appendix__what">original question and rule, with dated amendments and the later threshold interpretation</span></summary>
                  {data.reports.plan ? <Md text={data.reports.plan} /> : <Empty>Not exported.</Empty>}
                </details>
                <details>
                  <summary>What the agent received <span className="appendix__what">the task and its standing rules (AGENTS.md)</span></summary>
                  {data.reports.task && <Md text={data.reports.task} />}
                  {data.reports.rules && <Md text={data.reports.rules} />}
                </details>

                <h3 className="appendix__group">Analysis</h3>
                <details>
                  <summary>The agent’s method, season by season <span className="appendix__what">in its own words, with every choice it made without asking</span></summary>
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
                  <summary>The agent against the real results <span className="appendix__what">squads, luck, player-level accuracy, roles, overconfidence, power, the replication, the overall answer and next steps</span></summary>
                  {data.reports.why_different ? <Md text={data.reports.why_different} /> : <Empty>Not exported.</Empty>}
                </details>

                <h3 className="appendix__group">Reflection</h3>
                <details>
                  <summary>What went wrong, and how I found out <span className="appendix__what">the agent’s errors (M01–M03) and process issues (P01–P05)</span></summary>
                  {data.reports.mistakes ? <Md text={data.reports.mistakes} /> : <Empty>Not exported.</Empty>}
                </details>

                <h3 className="appendix__group">Verification</h3>
                <details>
                  <summary>Session notes <span className="appendix__what">written while each agent ran: what it did, every scan, every answer I gave it</span></summary>
                  {data.reports.observations ? <Md text={data.reports.observations} /> : <Empty>Not exported.</Empty>}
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
            separate workspace outside the project. Squads built and scored outside the evaluated sessions: Python, pandas and SciPy, original code written with help from Claude. Codex assisted with a later review of saved results, wording and consistency checks. No player-level prediction tables are displayed here.
          </p>
          <p className="colophon__meta">20595 Business Analytics, Bocconi. Not affiliated with fantacalcio.it.</p>
        </div>
      </footer>
    </>
  );
}
