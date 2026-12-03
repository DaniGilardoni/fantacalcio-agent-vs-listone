import { useEffect, useState } from 'react';
import type { Auction, AuctionAccuracy, AuctionBet, AuctionByRole, AuctionResult, ClaimCheck, ComparisonSummary, Findings, Forecast, ForecastItem, ForecastScore, Manifest, ReportData, Summary } from './types';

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

async function loadAuction(m: Manifest['auction']): Promise<Auction | null> {
  if (!m) return null;
  const [result, accuracy, bets, byRole] = await Promise.all([
    getJSON<AuctionResult>(m.result),
    getJSON<AuctionAccuracy[]>(m.accuracy),
    getJSON<AuctionBet[]>(m.bets),
    getJSON<AuctionByRole[]>(m.by_role),
  ]);
  if (!result) return null;
  return { result, accuracy: accuracy ?? [], bets: bets ?? [], byRole: byRole ?? [], runs: m.runs ?? [] };
}

async function loadReport(): Promise<ReportData | null> {
  const manifest = await getJSON<Manifest>('manifest.json');
  if (!manifest) return null;
  const c = manifest.comparison;
  const [auction, real, summary, forecasts, agentFindings, scores, detail, compSummary, claims] = await Promise.all([
    loadAuction(manifest.auction ?? null),
    getJSON<Findings>(manifest.analysis),
    getJSON<Summary>(manifest.summary),
    Promise.all(manifest.forecasts.map((r) => getJSON<Forecast>(r.file))),
    Promise.all(manifest.analyses.map((r) => getJSON<Findings>(r.file))),
    getJSON<ForecastScore[]>(c.forecast_scores),
    getJSON<ForecastItem[]>(c.forecast_detail),
    getJSON<ComparisonSummary[]>(c.summary),
    getJSON<ClaimCheck[]>(c.claims),
  ]);
  const keys = Object.keys(manifest.reports) as (keyof Manifest['reports'])[];
  const texts = await Promise.all(keys.map((k) => getText(manifest.reports[k])));
  const reports: ReportData['reports'] = {};
  keys.forEach((k, i) => {
    const t = texts[i];
    if (t) reports[k] = t;
  });
  return {
    manifest,
    auction,
    real,
    summary,
    forecasts: forecasts.filter((f): f is Forecast => !!f).sort((a, b) => b.season.localeCompare(a.season)),
    agents: manifest.analyses.flatMap((run, i) => {
      const f = agentFindings[i];
      return f ? [{ run, findings: f }] : [];
    }),
    scores: scores ?? [],
    detail: detail ?? [],
    compSummary: compSummary ?? [],
    claims: claims ?? [],
    reports,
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

// ---------- number formats ----------

export const fmt = (v: number | null | undefined, digits = 2) =>
  v === null || v === undefined || Number.isNaN(v) ? '–' : v.toLocaleString('en-GB', { minimumFractionDigits: digits, maximumFractionDigits: digits });

export const signed = (v: number, digits = 1) => `${v > 0 ? '+' : v < 0 ? '−' : ''}${Math.abs(v).toFixed(digits)}`;

export const int = (v: number) => Math.round(v).toLocaleString('en-GB');

export const seasonLabel = (s: string) => s.replace('_', '/');

// ---------- Markdown reports ----------

export interface MdSection {
  heading: string;
  body: string;
}

/** Split a report into its "## " sections. */
export function sections(md: string | null | undefined): MdSection[] {
  if (!md) return [];
  return md
    .split(/^## /m)
    .slice(1)
    .map((p) => {
      const nl = p.indexOf('\n');
      return { heading: (nl === -1 ? p : p.slice(0, nl)).trim(), body: nl === -1 ? '' : p.slice(nl + 1) };
    });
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
