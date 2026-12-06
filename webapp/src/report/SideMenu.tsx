import { useEffect, useRef } from 'react';

export type NavItem = readonly [id: string, label: string, group: string];

const reduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

/** Slide-in contents drawer: every slide, grouped, the one in view marked. Click jumps there. */
export function SideMenu({ items, current, open, onClose }: { items: readonly NavItem[]; current: number; open: boolean; onClose: () => void }) {
  const panel = useRef<HTMLElement>(null);

  // Move focus into the drawer on open (to the slide in view), and keep Esc closing it.
  useEffect(() => {
    if (!open) return;
    const target = panel.current?.querySelector<HTMLElement>('[aria-current="true"]') ?? panel.current?.querySelector<HTMLElement>('a');
    target?.focus({ preventScroll: true });
    target?.scrollIntoView({ block: 'nearest' });
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && onClose();
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [open, onClose]);

  const go = (id: string) => (e: React.MouseEvent) => {
    e.preventDefault();
    onClose();
    document.getElementById(id)?.scrollIntoView({ behavior: reduced() ? 'auto' : 'smooth' });
    history.replaceState(null, '', `#${id}`);
  };

  const groups = items.reduce<{ name: string; rows: { item: NavItem; i: number }[] }[]>((acc, item, i) => {
    const last = acc[acc.length - 1];
    if (last && last.name === item[2]) last.rows.push({ item, i });
    else acc.push({ name: item[2], rows: [{ item, i }] });
    return acc;
  }, []);

  return (
    <>
      <div className={`sidemenu__scrim${open ? ' is-open' : ''}`} onClick={onClose} aria-hidden="true" />
      <nav ref={panel} id="sidemenu" className={`sidemenu${open ? ' is-open' : ''}`} aria-label="Chapters" {...(open ? {} : { inert: '' })}>
        <div className="sidemenu__head">
          <span>Contents</span>
          <button type="button" className="sidemenu__close" onClick={onClose} aria-label="Close contents">×</button>
        </div>
        {groups.map((g) => (
          <div key={g.name} className="sidemenu__group">
            <h3 className="sidemenu__gname">{g.name}</h3>
            <ol>
              {g.rows.map(({ item: [id, label], i }) => (
                <li key={id}>
                  <a href={`#${id}`} onClick={go(id)} className={i === current ? 'is-current' : i < current ? 'is-past' : undefined} aria-current={i === current ? 'true' : undefined}>
                    <span className="sidemenu__n">{String(i + 1).padStart(2, '0')}</span>
                    <span>{label}</span>
                  </a>
                </li>
              ))}
            </ol>
          </div>
        ))}
        <ul className="sidemenu__keys">
          <li><kbd>←</kbd> <kbd>→</kbd> chapters</li>
          <li><kbd>M</kbd> menu</li>
          <li><kbd>Esc</kbd> close</li>
        </ul>
      </nav>
    </>
  );
}
