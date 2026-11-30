"""
03_combinations_scan.py
Enumerate combinations of service values (one value per service column) in the
low-risk group and score each cell against the low-risk baseline.

A cell is flagged as a candidate only if:
  * it has at least MIN_N customers,
  * its churn rate is clearly above baseline: Wilson 95% CI lower bound > baseline
    AND churn_rate / baseline >= MIN_RATIO,
  * every constituent "Column=Value" is NOT clearly above baseline on its own
    (its marginal Wilson CI lower bound <= baseline OR marginal ratio < MIN_RATIO),
  * the association survives Benjamini-Hochberg FDR control across all cells tested.

This script is exploratory: it writes the full ranked table, and the final
selection / validation is done in 04_findings.py.

Outputs:
  workspace/tables/03_combination_scan_all.csv
  workspace/tables/03_combination_scan_candidates.csv
"""
import os
import math
import itertools
import pandas as pd
from scipy.stats import binomtest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(BASE, "data", "clean.csv")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tables")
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
baseline = low["churned"].mean()
print(f"[load] low-risk n={n_low}, baseline={baseline:.6f}")


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


# ---- marginal status for every Column=Value ----
marg = {}
for col in SERVICE_COLS:
    for val, grp in low.groupby(col):
        n = len(grp)
        k = int(grp["churned"].sum())
        p = k / n
        lo, hi = wilson(k, n)
        marg[(col, val)] = {
            "n": n, "churn_rate": p, "ratio": p / baseline,
            "ci_low": lo, "ci_high": hi,
            # "clearly above on its own" = statistical evidence that the
            # marginal churn rate exceeds the baseline (Wilson 95% CI low > baseline).
            "elevated_alone": lo > baseline,
        }

# ---- enumerate combinations ----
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
            constituents_elevated = [marg[(c, v)]["elevated_alone"] for c, v in zip(cols, vals)]
            rows.append({
                "k": k,
                "combination": " & ".join(combo),
                "n": n,
                "n_churn": kch,
                "churn_rate": p,
                "ratio_to_baseline": p / baseline,
                "wilson_ci_low": lo,
                "wilson_ci_high": hi,
                "p_value": pval,
                "ci_low_above_baseline": lo > baseline,
                "all_constituents_not_elevated": not any(constituents_elevated),
                "any_constituent_elevated": any(constituents_elevated),
            })

alltab = pd.DataFrame(rows)

# Benjamini-Hochberg FDR across all tested cells
alltab = alltab.sort_values("p_value").reset_index(drop=True)
m = len(alltab)
alltab["bh_rank"] = range(1, m + 1)
alltab["bh_threshold"] = alltab["p_value"] * m / alltab["bh_rank"]
# q-value: smallest BH threshold at which this cell is rejected
reject = alltab["p_value"] <= (alltab["bh_rank"] / m) * 0.05
# q-value via monotone adjustment
q = (alltab["p_value"] * m / alltab["bh_rank"]).values
q = pd.Series(q)
q = q[::-1].cummin()[::-1]
alltab["q_value_bh"] = q.values
alltab["bh_significant_0.05"] = alltab["q_value_bh"] <= 0.05

alltab.to_csv(os.path.join(OUT, "03_combination_scan_all.csv"), index=False)

cand = alltab[
    alltab["ci_low_above_baseline"]
    & (alltab["ratio_to_baseline"] >= MIN_RATIO)
    & alltab["all_constituents_not_elevated"]
    & alltab["bh_significant_0.05"]
].sort_values("ratio_to_baseline", ascending=False)
cand.to_csv(os.path.join(OUT, "03_combination_scan_candidates.csv"), index=False)

pd.set_option("display.width", 240)
print(f"[scan] tested cells (n>={MIN_N}, k<= {MAX_K}): {m}")
print(f"[scan] cells with CI low > baseline and ratio >= {MIN_RATIO}: "
      f"{int((alltab['ci_low_above_baseline'] & (alltab['ratio_to_baseline'] >= MIN_RATIO)).sum())}")
print(f"[scan] candidates with all constituents not elevated: {len(cand)}\n")
show = ["combination", "n", "churn_rate", "ratio_to_baseline",
        "wilson_ci_low", "wilson_ci_high", "p_value", "q_value_bh"]
print(cand[show].head(40).to_string(index=False, float_format=lambda x: f"{x:.4f}"))

# Also show the top elevated cells regardless of the constituent rule, for context
print("\n[context] top elevated cells regardless of constituent rule:")
top = alltab[alltab["ci_low_above_baseline"] & (alltab["ratio_to_baseline"] >= MIN_RATIO)]
print(top[show + ["any_constituent_elevated"]].head(25)
      .to_string(index=False, float_format=lambda x: f"{x:.4f}"))
print("\n[done] wrote 03_combination_scan_all.csv, 03_combination_scan_candidates.csv")
