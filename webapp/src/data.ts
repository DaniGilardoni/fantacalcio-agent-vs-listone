import { useEffect, useState } from 'react';
import type { Comparison, Findings, Manifest, ReportData } from './types';

const BASE = `${import.meta.env.BASE_URL}data/`;

/** Fetch a file from public/data; null if it is missing (the dev server answers missing files with index.html). */
async function fetchOk(path: string | null): Promise<Response | null> {
  if (!path) return null;
  try {
    const r = await fetch(BASE + path, { cache: 'no-cache' });
    if (!r.ok || (r.headers.get('content-type') ?? '').includes('text/html')) return null;
    return r;
  } catch {
    return null;
  }
}

async function getJSON<T>(path: string | null): Promise<T | null> {
  const r = await fetchOk(path);
  try {
    return r ? ((await r.json()) as T) : null;
  } catch {
    return null;
  }
}

async function getText(path: string | null): Promise<string | null> {
  const r = await fetchOk(path);
  return r ? r.text() : null;
}

async function loadReport(): Promise<ReportData | null> {
  const manifest = await getJSON<Manifest>('manifest.json');
  if (!manifest) return null;
  const [presentation, memoTask, memoRules] = await Promise.all([
    getText(manifest.reports.presentation ?? null),
    getText(manifest.reports.memo_task ?? null),
    getText(manifest.reports.memo_rules ?? null),
  ]);
  const [analysis, comparison, why, mistakes, method, agents] = await Promise.all([
    getJSON<Findings>(manifest.analysis),
    getJSON<Comparison>(manifest.comparison),
    getText(manifest.reports.why_different),
    getText(manifest.reports.mistakes),
    getText(manifest.reports.method ?? null),
    Promise.all(manifest.agent_runs.map((r) => getJSON<Findings>(r.findings))),
  ]);
  const ofVariant = (v: string) =>
    agents.filter((a, i): a is Findings => a !== null && (manifest.agent_runs[i].variant ?? 'main') === v);
  const clarifiedComparison = await getJSON<Comparison>(manifest.comparison_variants?.clarified ?? null);
  return {
    manifest, analysis, comparison, why, mistakes, method, presentation, memoTask, memoRules,
    agents: ofVariant('main'),
    clarified: { agents: ofVariant('clarified'), comparison: clarifiedComparison },
  };
}

export function useReport(): { data: ReportData | null; loading: boolean } {
  const [state, setState] = useState<{ data: ReportData | null; loading: boolean }>({ data: null, loading: true });
  useEffect(() => {
    let alive = true;
    loadReport().then((data) => alive && setState({ data, loading: false }));
    return () => {
      alive = false;
    };
  }, []);
  return state;
}

/** Same normalisation as results/comparison/compare.py: lower-case, no spaces around '=', items sorted. */
export function comboKey(items: string[]): string {
  return items
    .map((i) => i.trim().toLowerCase().replace(/\s+/g, ' ').replace(/\s*=\s*/g, '='))
    .sort()
    .join(' & ');
}

export const pct = (v: number | null | undefined, digits = 1) =>
  v === null || v === undefined || Number.isNaN(v) ? '–' : `${(v * 100).toFixed(digits)}%`;

export const int = (v: number | null | undefined) =>
  v === null || v === undefined || Number.isNaN(v) ? '–' : Math.round(v).toLocaleString('en-GB');

// ---------- the two Markdown reports ----------

export interface MdSection {
  id: string | null;
  heading: string;
  body: string;
}

/** Split a report into its "## " sections; an id like D01 or M02 is taken from the start of the heading. */
export function sections(md: string | null): MdSection[] {
  if (!md) return [];
  return md
    .split(/^## /m)
    .slice(1)
    .map((p) => {
      const nl = p.indexOf('\n');
      const heading = (nl === -1 ? p : p.slice(0, nl)).trim();
      return { id: heading.match(/^([A-Z]\d+)\b/)?.[1] ?? null, heading, body: nl === -1 ? '' : p.slice(nl + 1) };
    });
}

/** The text of a "- **Name:** text" bullet, up to the next bullet, rule or heading. */
export function field(body: string, name: string): string | null {
  const re = new RegExp(`^- \\*\\*${name}[^*]*:\\*\\*\\s*([\\s\\S]*?)(?=\\n- \\*\\*|\\n---|\\n## |$)`, 'm');
  const m = body.match(re);
  return m ? m[1].trim() : null;
}

/** Heading without its "D01 — " prefix. */
export function title(heading: string): string {
  return heading.replace(/^[A-Z]\d+\s*[—–-]\s*/, '');
}

/** Combination keys named in backticks on a section's **Combination:** line. */
export function combosOf(body: string): string[] {
  const line = field(body, 'Combination') ?? '';
  return Array.from(line.matchAll(/`([^`]+)`/g))
    .map((m) => m[1])
    .filter((c) => c.includes('=') && !/^TODO/i.test(c))
    .map((c) => comboKey(c.split(/\s*&\s*/)));
}

/** "### Name" blocks inside one section body. */
export function subsections(body: string | null): { heading: string; body: string }[] {
  if (!body) return [];
  return body
    .split(/^### /m)
    .slice(1)
    .map((p) => {
      const nl = p.indexOf('\n');
      return { heading: (nl === -1 ? p : p.slice(0, nl)).trim(), body: nl === -1 ? '' : p.slice(nl + 1).trim() };
    });
}

/** The items of the Markdown lists in a body ("- x" or "1. x"). */
export function items(body: string | null): string[] {
  if (!body) return [];
  return body
    .split('\n')
    .filter((l) => /^\s*(?:[-*]|\d+\.)\s+/.test(l))
    .map((l) => l.replace(/^\s*(?:[-*]|\d+\.)\s+/, '').trim());
}

/** The body without its list items (intro and closing lines). */
export function prose(body: string | null): string {
  if (!body) return '';
  return body
    .split('\n')
    .filter((l) => !/^\s*(?:[-*]|\d+\.)\s+/.test(l))
    .join('\n')
    .trim();
}
