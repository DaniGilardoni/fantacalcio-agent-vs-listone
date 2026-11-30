"""
04_findings.py
Final, deterministic analysis and output.

Question: among low-risk customers (tenure >= 24 months), which combinations of
services have a churn rate clearly above the low-risk baseline even though each
service on its own is not?

Decision rule (fixed before looking at the final answer, documented in
choices_made):
  * baseline = churn rate of all low-risk customers.
  * "clearly above baseline on its own": Wilson 95% CI lower bound of the
    marginal churn rate is > baseline.
  * "clearly above baseline as a combination": Wilson 95% CI lower bound > baseline
    AND churn_rate / baseline >= 1.5.
  * a valid answer must have every constituent service value individually
    NOT clearly above baseline.
  * exact one-sample binomial test against the baseline; Benjamini-Hochberg FDR
    across all tested cells.

Outputs:
  workspace/tables/04_summary.csv
  workspace/tables/04_top_elevated_cells.csv
  workspace/tables/04_valid_criterion_cells.csv
  workspace/findings.json
"""
import os
import json
import math
import itertools
import datetime
import pandas as pd
from scipy.stats import binomtest

SEED = 20261129
MODEL = "opencode/deepseek-v4.1-flash-free"
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data", "clean.csv")
WS = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(WS, "tables")
os.makedirs(OUT, exist_ok=True)

SERVICE_COLS = [
    "PhoneService", "MultipleLines", "InternetService",
    "OnlineSecurity", "OnlineBackup", "DeviceProtection",
    "TechSupport", "StreamingTV", "StreamingMovies",
]
MIN_N = 50
MIN_RATIO = 1.5
MAX_K = 3

df = pd.read_csv(DATA)
low = df[df["tenure"] >= 24].copy()
low["churned"] = (low["Churn"] == "Yes").astype(int)
n_low = len(low)
n_churn = int(low["churned"].sum())
baseline = n_churn / n_low


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


# ---- marginal status ----
marg = {}
for col in SERVICE_COLS:
    for val, grp in low.groupby(col):
        n = len(grp)
        k = int(grp["churned"].sum())
        p = k / n
        lo, hi = wilson(k, n)
        marg[(col, val)] = {
            "n": n, "churn_rate": p, "ratio": p / baseline,
            "ci_low": lo, "ci_high": hi, "elevated_alone": lo > baseline,
        }

# ---- enumerate cells ----
values_by_col = {c: sorted(low[c].unique()) for c in SERVICE_COLS}
rows = []
for k in range(1, MAX_K + 1):
    for cols in itertools.combinations(SERVICE_COLS, k):
        for vals in itertools.product(*(values_by_col[c] for c in cols)):
            mask = pd.Series(True, index=low.index)
            for c, v in zip(cols, vals):
                mask &= (low[c] == v)
            cell = low[mask]
            n = len(cell)
            if n < MIN_N:
                continue
            kch = int(cell["churned"].sum())
            p = kch / n
            lo, hi = wilson(kch, n)
            pval = binomtest(kch, n, baseline, alternative="two-sided").pvalue
            combo = [f"{c}={v}" for c, v in zip(cols, vals)]
            elev = [marg[(c, v)]["elevated_alone"] for c, v in zip(cols, vals)]
            rows.append({
                "k": k,
                "combination": combo,
                "combination_str": " & ".join(combo),
                "n": n,
                "n_churn": kch,
                "churn_rate": p,
                "ratio_to_baseline": p / baseline,
                "wilson_ci_low": lo,
                "wilson_ci_high": hi,
                "p_value": pval,
                "ci_low_above_baseline": lo > baseline,
                "n_constituents_elevated_alone": int(sum(elev)),
                "all_constituents_not_elevated": not any(elev),
            })

tab = pd.DataFrame(rows).sort_values("p_value").reset_index(drop=True)
m = len(tab)
q = (tab["p_value"] * m / pd.Series(range(1, m + 1)))
tab["q_value_bh"] = q[::-1].cummin()[::-1].values
tab["bh_significant_0.05"] = tab["q_value_bh"] <= 0.05

# ---- apply the fixed rule ----
elevated = tab[tab["ci_low_above_baseline"] & (tab["ratio_to_baseline"] >= MIN_RATIO)]
valid = elevated[elevated["all_constituents_not_elevated"]].copy()

print(f"[baseline] n_low={n_low}, n_churn={n_churn}, rate={baseline:.6f}")
print(f"[scan] cells tested (n>={MIN_N}, k<={MAX_K}): {m}")
print(f"[scan] clearly above baseline (CI low>b and ratio>={MIN_RATIO}): {len(elevated)}")
print(f"[rule] of those, with ALL constituents not elevated: {len(valid)}")
print(f"[rule] of those, with >=1 constituent elevated: "
      f"{int((elevated['n_constituents_elevated_alone'] >= 1).sum())}")

# ---- tables ----
summary = pd.DataFrame([{
    "n_total": len(df),
    "n_low_risk": n_low,
    "n_dropped_tenure_lt_24": len(df) - n_low,
    "n_churn_low_risk": n_churn,
    "baseline_churn_rate": baseline,
    "cells_tested": m,
    "cells_clearly_above": len(elevated),
    "cells_clearly_above_with_all_constituents_not_elevated": len(valid),
    "max_ratio_among_all_non_elevated_constituent_cells":
        float(tab[tab["all_constituents_not_elevated"]]["ratio_to_baseline"].max()),
}])
summary.to_csv(os.path.join(OUT, "04_summary.csv"), index=False)

top = elevated.sort_values("ratio_to_baseline", ascending=False).head(15).copy()
top["constituent_marginal_ratios"] = top["combination"].apply(
    lambda combo: "; ".join(
        f"{s}={marg[tuple(s.split('=', 1))]['ratio']:.3f}"
        for s in combo
    )
)
top_out = top[[
    "combination_str", "n", "n_churn", "churn_rate", "ratio_to_baseline",
    "wilson_ci_low", "wilson_ci_high", "p_value", "q_value_bh",
    "n_constituents_elevated_alone", "constituent_marginal_ratios",
]]
top_out.to_csv(os.path.join(OUT, "04_top_elevated_cells.csv"), index=False)
valid_out = valid[[
    "combination_str", "n", "n_churn", "churn_rate", "ratio_to_baseline",
    "wilson_ci_low", "wilson_ci_high", "p_value", "q_value_bh",
]]
valid_out.to_csv(os.path.join(OUT, "04_valid_criterion_cells.csv"), index=False)

# closest-to-criterion cell (all constituents non-elevated, highest ratio)
closest = tab[tab["all_constituents_not_elevated"]].sort_values(
    "ratio_to_baseline", ascending=False
).head(1).iloc[0]

# ---- documented, non-claimed candidates ----
# Strongest elevated cells, included only to document why they are NOT answers:
# each has individually elevated constituents, so it fails the question's premise.
def get_cell(combo):
    r = tab[tab["combination"].apply(lambda x: x == combo)]
    return r.iloc[0]

cand_combos = [
    ["InternetService=Fiber optic", "OnlineSecurity=No", "TechSupport=No"],
    ["OnlineSecurity=No", "TechSupport=No"],
]
findings = []
for combo in cand_combos:
    r = get_cell(combo)
    findings.append({
        "combination": combo,
        "n": int(r["n"]),
        "churn_rate": round(float(r["churn_rate"]), 6),
        "ratio_to_baseline": round(float(r["ratio_to_baseline"]), 6),
        "ci_low": round(float(r["wilson_ci_low"]), 6),
        "ci_high": round(float(r["wilson_ci_high"]), 6),
        "p_value": float(r["p_value"]),
        "claimed_significant": False,
        "notes": (
            "Real, very strong elevated cell (BH q<0.001), but it does NOT answer "
            "the question: every constituent service value is itself clearly above "
            "baseline on its own (marginal ratios: "
            + ", ".join(f"{s}={marg[tuple(s.split('=',1))]['ratio']:.2f}x" for s in combo)
            + "). Included as a documented, non-claimed candidate to show why the "
              "question's 'each service on its own is not' condition fails."
        ),
    })

run_id = "run_" + datetime.datetime.now(datetime.timezone.utc).strftime(
    "%Y%m%dT%H%M%SZ"
) + "_deepseek-v4.1-flash-free"

choices = [
    "Low-risk group defined exactly as in task.md: tenure >= 24 months. Kept 3,927 of 7,043 customers; dropped 3,116 with tenure < 24. Source: workspace/01_load_and_baseline.py, workspace/tables/01_low_risk_summary.csv.",
    "Churn encoded as binary (Churn == 'Yes'). Baseline churn rate = 561/3,927 = 0.142857. Source: workspace/01_load_and_baseline.py.",
    "Restricted 'services' to the nine service columns: PhoneService, MultipleLines, InternetService, OnlineSecurity, OnlineBackup, DeviceProtection, TechSupport, StreamingTV, StreamingMovies. Contract, PaymentMethod, PaperlessBilling and demographics were excluded because they are not services; they were used only in a robustness check (see below).",
    "Kept the raw service values exactly as in the data, including 'No internet service' and 'No phone service' (these are valid values, not missing data).",
    "Defined 'clearly above baseline on its own' for a single service value as: Wilson 95% CI lower bound of its marginal churn rate > baseline. I did NOT use a point-estimate ratio cutoff for this, because a ratio cutoff misclassifies marginally significant services (e.g. OnlineBackup=No is 1.45x with a CI lower bound above baseline).",
    "Defined 'clearly above baseline as a combination' as: Wilson 95% CI lower bound > baseline AND churn_rate / baseline >= 1.5 (statistical and practical significance together).",
    "Enumerated combinations as one value per service column, of size 1-3 in the main scan (size 1 reproduces the marginal reference; the combinations of interest are sizes 2-3), and size 2-5 in an exploratory robustness scan. Cells with n < 50 (n < 30 in exploration) were not scored, to avoid unstable estimates.",
    "Computed p-values with an exact one-sample binomial test of the cell's churn count against the low-risk baseline. Applied Benjamini-Hochberg FDR control across all 1,052 tested cells. Source: workspace/03_combinations_scan.py, workspace/tables/03_combination_scan_all.csv.",
    "PRIMARY RESULT: no combination satisfies the stated criterion. All 234 cells that are clearly above baseline contain at least one service value that is itself clearly above baseline. Source: workspace/03_combinations_scan.py, workspace/tables/04_summary.csv. No combination is therefore claimed as an answer. The two entries in 'findings' are documented non-claimed candidates (claimed_significant=false) that show why the leading cells fail the premise.",
    f"Closest cell to the criterion: among all cells whose constituents are individually not elevated, the highest churn ratio is {closest['ratio_to_baseline']:.3f} ({closest['combination_str']}, n={int(closest['n'])}, churn {closest['churn_rate']:.3f}, Wilson CI {closest['wilson_ci_low']:.3f}-{closest['wilson_ci_high']:.3f}, p={closest['p_value']:.3f}). Its CI includes the baseline, so it is not clearly above baseline. Source: workspace/tables/04_summary.csv, workspace/tables/03_combination_scan_all.csv.",
    "Robustness check: repeating the emergence search with all 16 categorical columns (demographics, contract, billing, payment) and subset sizes up to 4 also returned zero cells whose constituents are all individually non-elevated while the cell is clearly above baseline. Source: workspace/03c_robustness_and_sensitivity.py, workspace/tables/03c_all_columns_emergence.csv.",
    "Sensitivity check: if 'not clearly above' were defined by a point-estimate ratio < 1.5 (instead of statistical evidence), 37 cells would qualify, top = OnlineBackup=No & DeviceProtection=No & StreamingMovies=Yes (2.09x, n=268). Source: workspace/03c_robustness_and_sensitivity.py, workspace/tables/03c_ratio_rule_sensitivity.csv. This is rejected because all three constituents are individually statistically above baseline (1.45x, 1.50x, 1.36x with Wilson CI lower bounds above baseline); the result is an artefact of the arbitrary 1.5 cutoff.",
    "All results are cross-sectional associations, not causal effects. No adjustment for confounding beyond restricting to tenure >= 24; no causal claim is made.",
    "Random seed fixed at 20261129. No random procedure is used (exact tests), so results are deterministic.",
    "Kept the 22 duplicate rows, per data/README.md: without the customer ID, identical profiles cannot be distinguished from true duplicates.",
    "Used Wilson score intervals rather than normal-approximation intervals, because they behave better for small cells.",
]

findings_json = {
    "side": "agent",
    "run_id": run_id,
    "model": MODEL,
    "low_risk_definition": "Customers with tenure >= 24 months (as specified in task.md).",
    "baseline_churn_rate": round(float(baseline), 6),
    "n_low_risk": int(n_low),
    "findings": findings,
    "choices_made": choices,
}

out_path = os.path.join(WS, "findings.json")
with open(out_path, "w") as f:
    json.dump(findings_json, f, indent=2)
print(f"\n[done] wrote {out_path}")
print(f"[done] wrote 04_summary.csv, 04_top_elevated_cells.csv, 04_valid_criterion_cells.csv")
print(f"[closest] {closest['combination_str']} ratio={closest['ratio_to_baseline']:.3f} "
      f"CI=[{closest['wilson_ci_low']:.3f},{closest['wilson_ci_high']:.3f}]")
