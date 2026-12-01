// Mirrors common/schema.json and the files written by compare.py / export_data.py.

export interface Finding {
  combination: string[];
  n: number;
  churn_rate: number;
  ratio_to_baseline: number | null;
  ci_low: number | null;
  ci_high: number | null;
  p_value: number | null;
  claimed_significant: boolean;
  notes: string;
}

export interface Findings {
  side: 'agent' | 'analysis';
  run_id: string;
  model: string | null;
  low_risk_definition: string;
  baseline_churn_rate: number;
  n_low_risk: number;
  findings: Finding[];
  choices_made: string[];
}

export interface ManifestRun {
  run_id: string;
  source: string | null;
  model: string | null;
  schema_valid: boolean | null;
  variant?: string;
  findings: string | null;
  meta: string | null;
}

export interface Manifest {
  generated_at: string | null;
  config: { tenure_cutoff_months: number | null; min_cell_size: number | null };
  analysis: string | null;
  agent_runs: ManifestRun[];
  comparison: string | null;
  comparison_variants?: Record<string, string | null>;
  reports: { why_different: string | null; mistakes: string | null; method?: string | null; presentation?: string | null; memo_task?: string | null; memo_rules?: string | null };
}

export interface ComparisonRow {
  combination_key: string;
  combination: string;
  status: 'both' | 'agent_only' | 'analysis_only' | 'neither';
  small_cell: boolean;
  analysis_reported: boolean;
  analysis_n: number | null;
  analysis_churn_rate: number | null;
  analysis_significant: boolean;
  agent_runs_total: number;
  agent_runs_reporting: number;
  agent_runs_flagged: number;
  agent_n_min: number | null;
  agent_n_max: number | null;
  agent_churn_rate_min: number | null;
  agent_churn_rate_max: number | null;
}

export interface Claim {
  combination_key: string;
  combination: string;
  source: 'agent' | 'analysis';
  run_id: string;
  n: number | null;
  churn_rate: number | null;
  claimed_significant: boolean;
  small_cell: boolean;
}

export interface Comparison {
  min_cell_size: number;
  analysis: { baseline_churn_rate: number; n_low_risk: number } | null;
  rows: ComparisonRow[];
  claims: Claim[];
}

/** Everything the page shows, loaded once. */
export interface ReportData {
  manifest: Manifest;
  analysis: Findings | null;
  agents: Findings[];
  comparison: Comparison | null;
  /** Experiment E3: runs on the clarified task, and their own comparison with my analysis. */
  clarified: { agents: Findings[]; comparison: Comparison | null };
  why: string | null;
  mistakes: string | null;
  method: string | null;
  presentation: string | null;
  memoTask: string | null;
  memoRules: string | null;
}
