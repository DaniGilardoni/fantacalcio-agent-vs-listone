import type { MdSection } from '../data';
import { field, title } from '../data';
import { Empty, Md } from './Md';

/** Where the agent went wrong: the M-entries of mistakes.md as rows, the full entry behind a disclosure; process notes last. */
export function Mistakes({ entries, process }: { entries: MdSection[]; process: MdSection | null }) {
  if (entries.length === 0) return <Empty>mistakes.md has no entries yet.</Empty>;
  return (
    <>
      <ol className="rows rows--band">
        {entries.map((s) => {
          const wrong = field(s.body, 'What went wrong') ?? field(s.body, 'What to check in `session.md`');
          const next = field(s.body, 'Implication for relying on the agent next time');
          return (
            <li className="row" id={s.id ?? undefined} key={s.heading}>
              <div className="row__head">
                <span className="row__id">{s.id}</span>
                <h3>{title(s.heading)}</h3>
              </div>
              <div className="row__body">
                {wrong && <Md text={wrong} />}
                {next && (
                  <p className="row__next">
                    <strong>Next time.</strong> {next.replace(/`/g, '')}
                  </p>
                )}
                <details>
                  <summary>Full entry: how I found out, mechanism, evidence</summary>
                  <Md text={s.body.replace(/\n---\s*$/, '')} />
                </details>
              </div>
            </li>
          );
        })}
      </ol>
      {process && (
        <details className="process">
          <summary>{process.heading}</summary>
          <Md text={process.body} />
        </details>
      )}
    </>
  );
}
