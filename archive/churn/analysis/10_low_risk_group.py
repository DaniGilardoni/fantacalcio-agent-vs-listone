"""Step 10: low-risk group, baseline churn rate, and each service on its own.

Input:   common/data/derived/clean.csv
Config:  [low_risk] tenure_cutoff_months, [analysis] alpha, [project] seed
Output:  results/analysis/tables/10_low_risk_summary.csv   one row: cutoff, n, churned, baseline, Wilson CI
         results/analysis/tables/10_single_services.csv    one row per service column x value

Plan steps 1-2 (common/plan.md). Single services are context only, not a filter.
Prints counts and rates only, never rows.

Run from the project root:  uv run python analysis/10_low_risk_group.py [--cutoff 36]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "common" / "scripts"))

import pandas as pd  # noqa: E402

from lib.config import load_config, require, set_seeds  # noqa: E402
from stats_helpers import SERVICE_COLUMNS, TABLES, binom_p, load_low_risk, rate_row  # noqa: E402


def tables_dir(cutoff: int, default_cutoff: int) -> Path:
    """Main run writes to tables/; a robustness cutoff writes to tables/cutoff_<N>/."""
    d = TABLES if cutoff == default_cutoff else TABLES / f"cutoff_{cutoff}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def main() -> None:
    cfg = load_config()
    set_seeds(int(require(cfg, "project.seed")))
    default_cutoff = int(require(cfg, "low_risk.tenure_cutoff_months"))
    alpha = float(require(cfg, "analysis.alpha"))
    ap = argparse.ArgumentParser()
    ap.add_argument("--cutoff", type=int, default=default_cutoff, help="override the tenure cutoff (robustness check)")
    cutoff = ap.parse_args().cutoff
    out = tables_dir(cutoff, default_cutoff)

    low = load_low_risk(cutoff)
    n, k = len(low), int(low["churn"].sum())
    base = rate_row(k, n, 1.0, alpha)
    baseline = base["churn_rate"]
    summary = pd.DataFrame(
        [{"tenure_cutoff_months": cutoff, "n_low_risk": n, "churned": k, "baseline_churn_rate": baseline,
          "ci_low": base["ci_low"], "ci_high": base["ci_high"]}]
    )
    summary.to_csv(out / "10_low_risk_summary.csv", index=False)
    print(f"low-risk group: n={n}, churned={k}, baseline={baseline:.4f} (95% Wilson {base['ci_low']:.4f}-{base['ci_high']:.4f})")

    rows = []
    for col in SERVICE_COLUMNS:
        for value, g in low.groupby(col):
            r = rate_row(int(g["churn"].sum()), len(g), baseline, alpha)
            r["p_vs_baseline_two_sided"] = binom_p(r["churned"], r["n"], baseline, "two-sided")
            rows.append({"column": col, "value": value, "item": f"{col}={value}", **r})
    singles = pd.DataFrame(rows)
    singles.to_csv(out / "10_single_services.csv", index=False)
    above = singles["ci_low"] > baseline
    print(f"single services: {len(singles)} column=value cells; {int(above.sum())} with Wilson CI entirely above baseline")
    print(f"wrote {out.relative_to(ROOT)}/10_low_risk_summary.csv and 10_single_services.csv")


if __name__ == "__main__":
    main()
