import { useState } from 'react';
import type { ReactNode } from 'react';

export interface TipState {
  x: number;
  y: number;
  content: ReactNode;
}

/** One tooltip per chart, positioned in the chart's own box (percent of its width and height). */
export function useTip() {
  const [tip, setTip] = useState<TipState | null>(null);
  /** Props for a mark: hover and keyboard focus show the tooltip, leaving hides it. */
  const bind = (x: number, y: number, content: ReactNode, label: string) => ({
    tabIndex: 0,
    role: 'img' as const,
    'aria-label': label,
    onMouseEnter: () => setTip({ x, y, content }),
    onFocus: () => setTip({ x, y, content }),
    onMouseLeave: () => setTip(null),
    onBlur: () => setTip(null),
  });
  const node = tip ? (
    <div className="tip" style={{ left: `${tip.x}%`, top: `${tip.y}%` }} role="status">
      {tip.content}
    </div>
  ) : null;
  return { bind, node };
}
