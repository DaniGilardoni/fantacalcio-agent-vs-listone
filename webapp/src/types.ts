// Mirrors the files written by webapp/scripts/export_data.py.

export type Role = 'P' | 'D' | 'C' | 'A';
export type Tier = 'low' | 'mid' | 'high';

export interface Summary {
  n_rows: number;
  n_players: number;
  seasons: string[];
  counts: ({ season: string } & Record<Role, number>)[];
  by_role_tier: { role: Role; price_tier: Tier; n: number; qt_i_min: number; qt_i_median: number; qt_i_max: number; fp_mean: number; points_per_credit: number }[];
  share_zero_apps: number;
}

// ---------- auction test (results/auction/, analysis/40_auction.py) ----------

export type Strategy = 'agent' | 'listone' | 'hindsight';

export interface AuctionSquad {
  season: string;
  strategy: Strategy;
  run_id: string | null;
  model: string;
  not_valued: number;
  cost: number;
  predicted_points: number;
  real_points: number;
  random_percentile: number;
  pct_of_hindsight: number;
}

export interface AuctionRandom {
  season: string;
  n: number;
  mean: number;
  sd: number;
  p5: number;
  p50: number;
  p95: number;
  max: number;
}

export interface AuctionResult {
  verdict: {
    seasons: { season: string; agent: number; listone: number; gap: number }[];
    agent_wins: number;
    seasons_compared: number;
    total_gap: number;
    typical_random_diff_total: number;
    typical_random_diff_season: Record<string, number>;
    result: 'agent wins' | 'listone wins' | 'draw';
  } | null;
  summary: AuctionSquad[];
  random: AuctionRandom[];
}

export interface AuctionAccuracy {
  season: string;
  strategy: 'agent' | 'listone';
  run_id: string | null;
  players: number;
  mae: number;
  corr: number;
}

export interface AuctionBet {
  season: string;
  run_id: string;
  shared_players: number;
  agent_only: number;
  agent_only_points: number;
  agent_only_cost: number;
  listone_only: number;
  listone_only_points: number;
  listone_only_cost: number;
}

export interface AuctionByRole {
  season: string;
  strategy: Strategy;
  role: Role;
  players: number;
  cost: number;
  real_points: number;
}

export interface AuctionRun {
  run_id: string;
  model: string;
  season: string;
  schema_valid: boolean | null;
  coverage: { auction_players: number; predicted: number; missing: number; unknown: number; duplicates: number } | null;
  method: string | null;
  choices_made: string[];
}

export interface Auction {
  result: AuctionResult;
  accuracy: AuctionAccuracy[];
  bets: AuctionBet[];
  byRole: AuctionByRole[];
  runs: AuctionRun[];
}

export interface Manifest {
  generated_at: string;
  summary: string | null;
  auction: { result: string | null; accuracy: string | null; bets: string | null; by_role: string | null; runs: AuctionRun[] } | null;
  reports: Record<'presentation' | 'why_different' | 'mistakes' | 'observations' | 'plan' | 'task' | 'rules', string | null>;
}

/** Everything the page shows, loaded once. */
export interface ReportData {
  manifest: Manifest;
  auction: Auction | null;
  summary: Summary | null;
  reports: Partial<Record<keyof Manifest['reports'], string>>;
}
