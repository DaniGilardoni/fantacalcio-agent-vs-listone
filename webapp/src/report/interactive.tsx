import { useEffect, useId, useRef, useState } from 'react';
import type { KeyboardEvent, ReactNode } from 'react';

const reduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

// ---------- tabs ----------

export interface TabDef {
  id: string;
  label: ReactNode;
  panel: ReactNode;
}

/** Accessible tabs: arrow keys move between tabs, only the active panel is rendered (it fades in on change). */
export function Tabs({ tabs, label, tone = 'light', initial }: { tabs: TabDef[]; label: string; tone?: 'light' | 'dark'; initial?: string }) {
  const [active, setActive] = useState(initial ?? tabs[0]?.id);
  const base = useId();
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const idx = Math.max(0, tabs.findIndex((t) => t.id === active));

  const onKey = (e: KeyboardEvent) => {
    const step = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
    const to = e.key === 'Home' ? 0 : e.key === 'End' ? tabs.length - 1 : step ? (idx + step + tabs.length) % tabs.length : -1;
    if (to < 0) return;
    e.preventDefault();
    e.stopPropagation();
    setActive(tabs[to].id);
    refs.current[to]?.focus();
  };

  const cur = tabs[idx];
  return (
    <div className={`tabs tabs--${tone}`}>
      <div className="tabs__list" role="tablist" aria-label={label} onKeyDown={onKey}>
        {tabs.map((t, i) => (
          <button
            key={t.id}
            ref={(el) => (refs.current[i] = el)}
            type="button"
            role="tab"
            id={`${base}-t-${t.id}`}
            aria-selected={i === idx}
            aria-controls={`${base}-p-${t.id}`}
            tabIndex={i === idx ? 0 : -1}
            className="tabs__tab"
            onClick={() => setActive(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>
      {cur && (
        <div key={cur.id} className="tabs__panel panel-in" role="tabpanel" id={`${base}-p-${cur.id}`} aria-labelledby={`${base}-t-${cur.id}`}>
          {cur.panel}
        </div>
      )}
    </div>
  );
}

// ---------- your call (a prediction the reader makes before the result) ----------

export type Call = 'agent' | 'draw' | 'listone';
const KEY = 'asta-your-call';

export function useCall(): [Call | null, (c: Call | null) => void] {
  const [call, setCall] = useState<Call | null>(() => {
    try {
      const v = localStorage.getItem(KEY);
      return v === 'agent' || v === 'draw' || v === 'listone' ? v : null;
    } catch {
      return null;
    }
  });
  const save = (c: Call | null) => {
    setCall(c);
    try {
      if (c) localStorage.setItem(KEY, c);
      else localStorage.removeItem(KEY);
    } catch {
      /* private mode: keep it in memory */
    }
  };
  return [call, save];
}

export const CALL_LABEL: Record<Call, ReactNode> = { agent: 'The agent wins', draw: 'A draw', listone: <>The <em>listone</em> wins</> };

const CALLS: Call[] = ['agent', 'draw', 'listone'];

export function YourCall({ call, onCall }: { call: Call | null; onCall: (c: Call | null) => void }) {
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const onKey = (e: KeyboardEvent) => {
    const step = e.key === 'ArrowDown' || e.key === 'ArrowRight' ? 1 : e.key === 'ArrowUp' || e.key === 'ArrowLeft' ? -1 : 0;
    if (!step) return;
    e.preventDefault();
    const to = (Math.max(0, CALLS.indexOf(call ?? 'agent')) + (call ? step : 0) + CALLS.length) % CALLS.length;
    onCall(CALLS[to]);
    refs.current[to]?.focus();
  };
  return (
    <div className="call">
      <p className="call__k">Your call</p>
      <h3 className="call__q">Three seasons, same budget. Who comes out on top?</h3>
      <div className="call__opts" role="radiogroup" aria-label="Your prediction" onKeyDown={onKey}>
        {CALLS.map((c, i) => (
          <button key={c} ref={(el) => (refs.current[i] = el)} type="button" role="radio" aria-checked={call === c} tabIndex={call ? (call === c ? 0 : -1) : i === 0 ? 0 : -1} className={`call__opt call__opt--${c}`} onClick={() => onCall(c)}>
            {CALL_LABEL[c]}
          </button>
        ))}
      </div>
      <p className="call__note" aria-live="polite">
        {call ? <>Locked in. <a href="#result">See the result</a></> : 'Pick one: the result section will tell you if you were right.'}
      </p>
    </div>
  );
}

/** The reader's call against the referee's verdict. */
export function CallVerdict({ call, truth, onReset }: { call: Call | null; truth: Call; onReset: () => void }) {
  if (!call) return <p className="callv callv--none"><span><a href="#call">Make your call first</a>, then come back to see if you read the match right.</span></p>;
  const right = call === truth;
  return (
    <p className={`callv callv--${right ? 'right' : 'wrong'}`} role="status">
      <span className="callv__icon" aria-hidden="true">{right ? '✓' : '✗'}</span>
      <span>You said <strong>{CALL_LABEL[call]}</strong>. {right ? 'Spot on: you read the match better than the scoreboard.' : 'Not this time: the scoreboard alone can fool you.'}</span>
      <button type="button" className="callv__reset" onClick={onReset}>Reset</button>
    </p>
  );
}

// ---------- harness loop: the three steps light up in turn ----------

/** Steps that light up in turn, one pass only (under 5 seconds), then stop on the last.
 * Pauses on hover and keyboard focus; picking a step stops it. */
export function useCycle(n: number, ms = 2200) {
  const ref = useRef<HTMLDivElement>(null);
  const [on, setOn] = useState(0);
  const [playing, setPlaying] = useState(false);
  // Start the pass only once the steps are on screen.
  useEffect(() => {
    const el = ref.current;
    if (!el || reduced()) return;
    const io = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return;
      io.disconnect();
      setPlaying(true);
    }, { threshold: 0.6 });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  const [hover, setHover] = useState(false);
  const [focus, setFocus] = useState(false);
  useEffect(() => {
    if (!playing || hover || focus) return;
    if (on >= n - 1) {
      setPlaying(false);
      return;
    }
    const t = window.setTimeout(() => setOn((v) => v + 1), ms);
    return () => window.clearTimeout(t);
  }, [n, ms, on, playing, hover, focus]);
  const pick = (v: number) => {
    setOn(v);
    setPlaying(false);
  };
  const bind = {
    onMouseEnter: () => setHover(true),
    onMouseLeave: () => setHover(false),
    onFocus: () => setFocus(true),
    onBlur: (e: React.FocusEvent<HTMLElement>) => !e.currentTarget.contains(e.relatedTarget as Node | null) && setFocus(false),
  };
  return { ref, on, pick, bind };
}
