import { useState } from 'react';
import type { Coef, Forecast } from '../types';
import { seasonLabel } from '../data';
import { ROLES, RoleBadge, TERM_NAME } from './roles';

const SIG = 0.05;
const SYM = { positive: '+', negative: '−', about_zero: '0' } as const;
const WORD = { positive: 'positive', negative: 'negative', about_zero: 'about zero' } as const;
const ROWS = ['fm_prev', 'pv_prev', 'openplay_rate_prev', 'pen_share_prev', 'gs_rate_prev', 'pen_saved_prev'];

const truthSign = (c: Coef) => ((c.p_value ?? 1) >= SIG ? 'about_zero' : c.estimate > 0 ? 'positive' : 'negative');

/** The agent's 16 forecast coefficient signs against the real ones, as a role-by-term sheet. */
export function SignsGrid({ forecasts, coefs }: { forecasts: Forecast[]; coefs: Coef[] }) {
  const [season, setSeason] = useState(forecasts[0]?.season ?? '');
  const f = forecasts.find((x) => x.season === season);
  if (!f) return null;
  const right = f.coefficient_signs.filter((s) => {
    const c = coefs.find((k) => k.role === s.role && k.term === s.term);
    return c && truthSign(c) === s.sign;
  }).length;

  return (
    <div className="signs">
      <fieldset className="seg">
        <legend className="visually-hidden">Forecast season</legend>
        {forecasts.map((x) => (
          <span key={x.season}>
            <input type="radio" name="sign-season" id={`ss-${x.season}`} checked={season === x.season} onChange={() => setSeason(x.season)} />
            <label htmlFor={`ss-${x.season}`}>Forecast {seasonLabel(x.season)}</label>
          </span>
        ))}
      </fieldset>
      <div className="md-table" role="region" aria-label="Forecast and real coefficient signs" tabIndex={0}>
        <table className="signs__table">
          <thead>
            <tr>
              <th scope="col">Last season’s…</th>
              {ROLES.map((r) => <th key={r} scope="col"><RoleBadge role={r} size="sm" /></th>)}
            </tr>
          </thead>
          <tbody>
            {ROWS.map((term) => (
              <tr key={term}>
                <th scope="row">{TERM_NAME[term]}</th>
                {ROLES.map((r) => {
                  const s = f.coefficient_signs.find((x) => x.role === r && x.term === term);
                  const c = coefs.find((x) => x.role === r && x.term === term);
                  if (!s || !c) return <td key={r} className="signs__na" aria-label="not in the model">·</td>;
                  const t = truthSign(c);
                  const ok = t === s.sign;
                  return (
                    <td key={r} className={ok ? 'is-ok' : 'is-miss'} title={`Forecast ${WORD[s.sign]} (confidence ${s.confidence.toFixed(2)}); real ${WORD[t]}`}>
                      <span className="signs__fc">{SYM[s.sign]}</span>
                      <span className="signs__arrow" aria-hidden="true">→</span>
                      <span className="signs__re">{SYM[t]}</span>
                      <span className="signs__mark">{ok ? '✓' : '✗'}</span>
                      <span className="visually-hidden">forecast {WORD[s.sign]}, real {WORD[t]}, {ok ? 'right' : 'wrong'}</span>
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="signs__score"><strong>{right} of {f.coefficient_signs.length}</strong> signs right. Each cell: forecast → real. "0" = not different from zero at 5%.</p>
    </div>
  );
}
