"""Step 30: export my findings to results/analysis/findings.json in the common schema.

Input:   results/analysis/tables/10_low_risk_summary.csv, results/analysis/tables/20_pairs_tested.csv
Output:  results/analysis/findings.json   (validated against common/schema.json)

Which pairs go into `findings`: every tested pair that is significantly above baseline (q_above < alpha),
so the comparison with the agent can line them up. `claimed_significant` is true only for pairs that
also pass the interaction test (`qualifies`), i.e. the answer to the research question.
`p_value` is the BH-adjusted p of the interaction test; the other p-values are in `notes`.

Run from the project root:  uv run python analysis/30_export.py
"""
from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "common" / "scripts"))

import pandas as pd  # noqa: E402

from lib.config import RESULTS_ANALYSIS, load_config, require  # noqa: E402
from lib.schema import validate_findings  # noqa: E402
from stats_helpers import TABLES  # noqa: E402

OUT = RESULTS_ANALYSIS / "findings.json"


def build_findings(cfg: dict) -> dict:
    cutoff = int(require(cfg, "low_risk.tenure_cutoff_months"))
    min_cell = int(require(cfg, "analysis.min_cell_size"))
    alpha = float(require(cfg, "analysis.alpha"))
    for f in ("10_low_risk_summary.csv", "20_pairs_tested.csv"):
        if not (TABLES / f).exists():
            sys.exit(f"results/analysis/tables/{f} missing: run steps 10 and 20 first.")
    summary = pd.read_csv(TABLES / "10_low_risk_summary.csv").iloc[0]
    tested = pd.read_csv(TABLES / "20_pairs_tested.csv")
    above = tested[tested["q_above"] < alpha].sort_values(["qualifies", "q_interaction"], ascending=[False, True])

    findings = []
    for _, r in above.iterrows():
        findings.append(
            {
                "combination": [r["item_1"], r["item_2"]],
                "n": int(r["n"]),
                "churn_rate": float(r["churn_rate"]),
                "ratio_to_baseline": float(r["ratio_to_baseline"]),
                "ci_low": float(r["ci_low"]),
                "ci_high": float(r["ci_high"]),
                "p_value": float(r["q_interaction"]),
                "claimed_significant": bool(r["qualifies"]),
                "notes": (
                    f"BH q above baseline = {r['q_above']:.3g}; interaction OR = {r['interaction_odds_ratio']:.2f}, "
                    f"BH q = {r['q_interaction']:.3g}; rate expected without interaction = {r['expected_rate_no_interaction']:.3f}; "
                    f"singles' ratios to baseline = {r['single_1_ratio']:.2f} and {r['single_2_ratio']:.2f}."
                ),
            }
        )

    choices = [
        f"Low-risk group: tenure >= {cutoff} months (reasons in common/plan.md).",
        "Baseline: churn rate of the low-risk group (Churn == 'Yes').",
        "Services: the nine service columns (PhoneService, MultipleLines, InternetService, OnlineSecurity, OnlineBackup, "
        "DeviceProtection, TechSupport, StreamingTV, StreamingMovies); all values kept, including 'No internet service' / 'No phone service'.",
        "Combinations: pairs of values from two different service columns; triples not analysed.",
        "Dropped before testing: pairs whose customers are exactly those of one of their singles, and pairs selecting exactly "
        "the same customers as an earlier pair.",
        f"Minimum cell size: n >= {min_cell}; smaller cells kept in tables with a small_cell flag, never tested or reported.",
        "Above-baseline test: exact one-sided binomial test of the pair's churn count against the baseline rate.",
        "'Even though each service on its own is not' operationalised as a positive interaction: logistic regression "
        "churn ~ A + B + A:B within the low-risk group, one-sided Wald test on the interaction coefficient. Singles are not used as a filter.",
        "Pairs whose 2x2 table has an empty cell or a cell with no variation in churn are not tested (interaction not estimable).",
        f"Multiple comparisons: Benjamini-Hochberg FDR at alpha = {alpha}, separately for each test family.",
        "Confidence intervals: 95% Wilson score intervals (not adjusted for multiplicity).",
        f"A pair is reported as significant only if n >= {min_cell}, BH q above baseline < {alpha}, and the interaction is positive with BH q < {alpha}.",
        "findings lists every tested pair significantly above baseline; p_value is the BH-adjusted interaction p-value.",
        "Associations only: observational cross-section, no causal claim.",
        "Deterministic: exact tests and maximum-likelihood fits, no random procedure (seed fixed at 42 anyway).",
    ]
    return {
        "side": "analysis",
        "run_id": f"analysis_{date.today().isoformat()}",
        "model": None,
        "low_risk_definition": f"Customers with tenure >= {cutoff} months.",
        "baseline_churn_rate": float(summary["baseline_churn_rate"]),
        "n_low_risk": int(summary["n_low_risk"]),
        "findings": findings,
        "choices_made": choices,
    }


def main() -> None:
    cfg = load_config()
    findings = build_findings(cfg)
    errors = validate_findings(findings)
    if errors:
        sys.exit("findings do not match common/schema.json:\n  " + "\n  ".join(errors))
    OUT.write_text(json.dumps(findings, indent=2) + "\n", encoding="utf-8")
    n_sig = sum(f["claimed_significant"] for f in findings["findings"])
    print(f"Wrote {OUT.relative_to(ROOT)}: {len(findings['findings'])} pairs above baseline, {n_sig} qualify as combinations")


if __name__ == "__main__":
    main()
