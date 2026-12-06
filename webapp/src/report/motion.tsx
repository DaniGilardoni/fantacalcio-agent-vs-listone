import { useEffect, useRef, useState } from 'react';

const reduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/** Marks each [data-rv] block "is-in" the first time it scrolls into view. Content is visible without this
 * (the hidden starting state only applies under html.js, set in main.tsx). */
export function useReveal(ready: boolean) {
  useEffect(() => {
    if (!ready) return;
    const blocks = Array.from(document.querySelectorAll<HTMLElement>('[data-rv]'));
    if (reduced()) {
      blocks.forEach((s) => s.classList.add('is-in'));
      return;
    }
    const io = new IntersectionObserver(
      (entries) =>
        entries.forEach((e) => {
          if (e.isIntersecting) {
            e.target.classList.add('is-in');
            io.unobserve(e.target);
          }
        }),
      { threshold: 0, rootMargin: '0px 0px -12% 0px' },
    );
    blocks.forEach((s) => io.observe(s));
    return () => io.disconnect();
  }, [ready]);
}

/** A number that counts up from zero when it first scrolls into view. */
export function CountUp({ to, decimals = 0, suffix = '' }: { to: number; decimals?: number; suffix?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const [value, setValue] = useState(to);
  useEffect(() => {
    const el = ref.current;
    if (!el || reduced()) return;
    setValue(0);
    let raf = 0;
    const io = new IntersectionObserver(([e]) => {
      if (!e.isIntersecting) return;
      io.disconnect();
      const start = performance.now();
      const step = (now: number) => {
        const t = Math.min(1, (now - start) / 1100);
        setValue(to * (1 - Math.pow(1 - t, 3)));
        if (t < 1) raf = requestAnimationFrame(step);
      };
      raf = requestAnimationFrame(step);
    }, { threshold: 0.6 });
    io.observe(el);
    return () => {
      io.disconnect();
      cancelAnimationFrame(raf);
    };
  }, [to]);
  const text = value.toLocaleString('en-GB', { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  return (
    <span ref={ref} className="countup" aria-label={`${to.toLocaleString('en-GB', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}${suffix}`}>
      <span aria-hidden="true">{text}{suffix}</span>
    </span>
  );
}

/** Progress through the page (0 to 1), the chapter in view, and ← → to jump between chapters. */
export function useDeck(ids: readonly string[], ready: boolean): { progress: number; current: number } {
  const [progress, setProgress] = useState(0);
  const [current, setCurrent] = useState(0);
  useEffect(() => {
    if (!ready) return;
    const els = () => ids.map((id) => document.getElementById(id)).filter((e): e is HTMLElement => !!e);
    let ticking = false;
    const onScroll = () => {
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(() => {
        const max = document.documentElement.scrollHeight - window.innerHeight;
        setProgress(max > 0 ? Math.min(1, window.scrollY / max) : 0);
        const mid = window.scrollY + window.innerHeight * 0.4;
        const list = els();
        let idx = 0;
        list.forEach((el, i) => el.offsetTop <= mid && (idx = i));
        setCurrent(idx);
        ticking = false;
      });
    };
    const onKey = (ev: KeyboardEvent) => {
      if (ev.altKey || ev.ctrlKey || ev.metaKey) return;
      const el = ev.target as HTMLElement;
      if (['INPUT', 'TEXTAREA', 'SELECT'].includes(el.tagName) || el.closest?.('[role="tablist"],[role="radiogroup"],.chart__scroll')) return;
      if (ev.key !== 'ArrowRight' && ev.key !== 'ArrowLeft') return;
      const list = els();
      const mid = window.scrollY + window.innerHeight * 0.4;
      let idx = 0;
      list.forEach((el, i) => el.offsetTop <= mid && (idx = i));
      const target = list[Math.max(0, Math.min(list.length - 1, idx + (ev.key === 'ArrowRight' ? 1 : -1)))];
      if (target) {
        ev.preventDefault();
        target.scrollIntoView({ behavior: reduced() ? 'auto' : 'smooth' });
      }
    };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    window.addEventListener('keydown', onKey);
    return () => {
      window.removeEventListener('scroll', onScroll);
      window.removeEventListener('keydown', onKey);
    };
  }, [ids, ready]);
  return { progress, current };
}
