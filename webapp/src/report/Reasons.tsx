import type { MdSection } from '../data';
import { field, title } from '../data';
import { Empty, Md } from './Md';

/** Why they differ: one row per D-entry of why_different.md, the key fields shown, the rest behind a disclosure. */
export function Reasons({ entries }: { entries: MdSection[] }) {
  if (entries.length === 0) return <Empty>why_different.md has no entries yet.</Empty>;
  return (
    <ol className="rows">
      {entries.map((s) => {
        const agent = field(s.body, 'Agent says');
        const mine = field(s.body, 'I find');
        const why = field(s.body, 'Why they differ');
        const size = field(s.body, 'Practical size');
        const mistakes = Array.from((field(s.body, 'Mistakes') ?? '').matchAll(/\bM\d+\b/g)).map((m) => m[0]);
        return (
          <li className="row" id={s.id ?? undefined} key={s.heading}>
            <div className="row__head">
              <h3>
                <span className="row__id">{s.id}</span>
                {title(s.heading)}
              </h3>
            </div>
            <dl className="row__body">
              {agent && (<><dt>Agent says</dt><dd><Md text={agent} inline /></dd></>)}
              {mine && (<><dt>I find</dt><dd><Md text={mine} inline /></dd></>)}
              {why && (<><dt>Why</dt><dd><Md text={why} inline /></dd></>)}
              {size && (<><dt>Practical size</dt><dd><Md text={size} inline /></dd></>)}
              {mistakes.length > 0 && (
                <>
                  <dt>Agent mistake</dt>
                  <dd>{mistakes.map((m, i) => <span key={m}>{i > 0 && ', '}<a href={`#${m}`}>{m}</a></span>)}</dd>
                </>
              )}
            </dl>
          </li>
        );
      })}
    </ol>
  );
}
