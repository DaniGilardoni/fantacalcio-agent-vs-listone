// Mirrors common/schema.json, common/forecast_schema.json and the files written by export_data.py.

export type Role = 'P' | 'D' | 'C' | 'A';
export type Tier = 'low' | 'mid' | 'high';

export interface OosRow {
  test_season: string;
  r2_a: number;
  r2_b: number;
  r2_gain: number;
  rmse_a: number | null;
  rmse_b: number | null;
}

export interface Coef {
  role: Role;
  term: string;
  estimate: number;
  se: number | null;
  p_value: number | null;
}

export interface Cell {
  role: Role;
  price_tier: Tier;
  n: number;
  mean_residual: number;
  ci_low: number | null;
  ci_high: number | null;
  p_value: number | null;
  q_value: number | null;
  significant: boolean;
  points_per_credit: number | null;
}

export interface SeasonCell {
  season: string;
  role: Role;
  price_tier: Tier;
  n: number;
  mean_residual: number;
}

export interface Findings {
  side: 'agent' | 'analysis';
  run_id: string;
  model: string | null;
  n_rows: number;
  n_players: number;
  h1_main: OosRow & { gain_ci_low: number | null; gain_ci_high: number | null };
  h1_by_season: OosRow[];
  h1_in_sample: { joint_wald_p: number | null; coefficients: Coef[] };
  h2_cells: Cell[];
  h2_cells_by_season: SeasonCell[];
  answer: string;
  choices_made: string[];
}

export interface Forecast {
  run_id: string;
  model: string | null;
  season: string;
  h1: { r2_a: number; r2_b: number; r2_gain: number; confidence: number; why: string };
  coefficient_signs: { role: Role; term: string; sign: 'positive' | 'negative' | 'about_zero'; confidence: number; why: string }[];
  cells: { role: Role; price_tier: Tier; mean_residual: number; confidence: number; why: string }[];
  overall_reasoning: string;
}

export interface ForecastScore {
  run_id: string;
  season: string;
  h1_abs_err_r2_a: number;
  h1_abs_err_gain: number;
  coef_accuracy: number;
  coef_mean_conf: number;
  cell_mae: number;
  cell_sign_accuracy: number;
  cell_spearman: number;
}

export interface ForecastItem {
  run_id: string;
  season: string;
  part: 'h1' | 'coef_sign' | 'cell';
  item: string;
  truth: number | string;
  forecast: number | string;
  correct: boolean | null;
  confidence: number;
}

export interface ComparisonSummary {
  run_id: string;
  n_total: number;
  status: Record<string, number>;
  differs_by: { section: string; field: string; n: number; max_abs_diff: number }[];
}

export interface ClaimCheck {
  claim: string;
  source: string;
  statement: string;
  test: string;
  result: string;
  verdict: string;
}

export interface Summary {
  n_rows: number;
  n_players: number;
  seasons: string[];
  counts: ({ season: string } & Record<Role, number>)[];
  by_role_tier: { role: Role; price_tier: Tier; n: number; qt_i_min: number; qt_i_median: number; qt_i_max: number; fp_mean: number; points_per_credit: number }[];
  share_zero_apps: number;
}

export interface ManifestRun {
  run_id: string;
  model: string | null;
  schema_valid: boolean | null;
  file: string | null;
}

export interface Manifest {
  generated_at: string;
  analysis: string | null;
  summary: string | null;
  forecasts: (ManifestRun & { season: string; notes: string | null })[];
  analyses: (ManifestRun & { mode: string | null })[];
  comparison: Record<'forecast_scores' | 'forecast_detail' | 'recall_check' | 'run_variation' | 'summary' | 'claims', string | null>;
  reports: Record<'presentation' | 'why_different' | 'mistakes' | 'observations' | 'plan' | 'task' | 'rules', string | null>;
}

/** Everything the page shows, loaded once. */
export interface ReportData {
  manifest: Manifest;
  mine: Findings | null;
  summary: Summary | null;
  forecasts: Forecast[];
  agents: { run: Manifest['analyses'][number]; findings: Findings }[];
  scores: ForecastScore[];
  detail: ForecastItem[];
  compSummary: ComparisonSummary[];
  claims: ClaimCheck[];
  reports: Partial<Record<keyof Manifest['reports'], string>>;
}
