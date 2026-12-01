import { sections } from '../data';
import { Empty, Md } from './Md';

/** method.md as a section: the shared start, the two methods side by side, the reading table, what it means. */
type Part = 'shared' | 'pair' | 'differ' | 'practice';

export function Method({ text, parts: show = ['shared', 'pair', 'differ', 'practice'] }: { text: string | null; parts?: Part[] }) {
  const parts = sections(text);
  if (parts.length === 0) return <Empty>results/report/method.md has not been written yet.</Empty>;
  const find = (re: RegExp) => parts.find((p) => re.test(p.heading)) ?? null;
  const want = (p: Part) => show.includes(p);
  const shared = want('shared') ? find(/shared/i) : null;
  const agent = want('pair') ? find(/agent/i) : null;
  const mine = want('pair') ? find(/my analysis/i) : null;
  const differ = want('differ') ? find(/differ/i) : null;
  const practice = want('practice') ? find(/practice/i) : null;

  return (
    <>
      {shared && (
        <div className="method__shared">
          <h3>{shared.heading}</h3>
          <Md text={shared.body} />
        </div>
      )}
      {(agent || mine) && (
        <div className="method__pair">
          {[agent, mine].map((p, i) =>
            p ? (
              <article className="method__col" key={p.heading}>
                <h3>{p.heading}</h3>
                <Md text={p.body} />
              </article>
            ) : (
              <Empty key={i}>Not written yet.</Empty>
            ),
          )}
        </div>
      )}
      {differ && (
        <div className="method__differ">
          <h3>{differ.heading}</h3>
          <Md text={differ.body} />
        </div>
      )}
      {practice && (
        <div className="method__shared">
          <h3>{practice.heading}</h3>
          <Md text={practice.body} />
        </div>
      )}
    </>
  );
}
