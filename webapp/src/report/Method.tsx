import { sections } from '../data';
import { Empty, Md } from './Md';

/** method.md as a section: the shared start, the two methods side by side, the reading table, what it means. */
export function Method({ text }: { text: string | null }) {
  const parts = sections(text);
  if (parts.length === 0) return <Empty>results/report/method.md has not been written yet.</Empty>;
  const find = (re: RegExp) => parts.find((p) => re.test(p.heading)) ?? null;
  const shared = find(/shared/i);
  const agent = find(/agent/i);
  const mine = find(/my analysis/i);
  const differ = find(/differ/i);
  const practice = find(/practice/i);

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
