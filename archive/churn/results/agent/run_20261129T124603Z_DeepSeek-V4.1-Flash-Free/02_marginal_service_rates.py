"""
02_marginal_service_rates.py
For every value of every service column in the low-risk group, compute the
churn rate, its ratio to the low-risk baseline, a Wilson 95% CI, and a
two-sided exact binomial test against the baseline.

Purpose: identify which single service values are / are not "clearly above"
the low-risk baseline. These are the building blocks for the combination scan.

Outputs:
  workspace/tables/02_marginal_service_rates.csv
"""
import os
import math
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


rows = []
for col in SERVICE_COLS:
    for val, grp in low.groupby(col, sort=True):
        n = len(grp)
        k = int(grp["churned"].sum())
        p = k / n
        lo, hi = wilson(k, n)
        pval = binomtest(k, n, baseline, alternative="two-sided").pvalue
        rows.append({
            "column": col,
            "value": val,
            "n": n,
            "n_churn": k,
            "churn_rate": p,
            "ratio_to_baseline": p / baseline if baseline else None,
            "wilson_ci_low": lo,
            "wilson_ci_high": hi,
            "p_value_vs_baseline": pval,
            "ci_low_above_baseline": lo > baseline,
            "ci_high_below_baseline": hi < baseline,
        })

tab = pd.DataFrame(rows).sort_values(
    ["column", "churn_rate"], ascending=[True, False]
)
tab.to_csv(os.path.join(OUT, "02_marginal_service_rates.csv"), index=False)

pd.set_option("display.width", 200)
print(f"\n[baseline] {baseline:.4f}")
print(tab[["column", "value", "n", "churn_rate", "ratio_to_baseline",
           "wilson_ci_low", "wilson_ci_high", "p_value_vs_baseline"]]
      .to_string(index=False, float_format=lambda x: f"{x:.4f}"))
print("\n[done] wrote 02_marginal_service_rates.csv")
