"""
03b_explore_emergence.py
Exploratory search for emergent interactions: cells whose churn rate is
statistically above the low-risk baseline (Wilson 95% CI low > baseline)
while EVERY constituent service value is NOT statistically above baseline
on its own (marginal Wilson 95% CI low <= baseline).

Scans all subsets of 2..5 service columns, one value per column, cells with
at least MIN_N customers. Purely exploratory; used to decide the final,
pre-specified rule in 04_findings.py.

Output:
  workspace/tables/03b_emergence_exploration.csv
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
MIN_N = 30

df = pd.read_csv(DATA)
low = df[df["tenure"] >= 24].copy()
low["churned"] = (low["Churn"] == "Yes").astype(int)
n_low = len(low)
baseline = low["churned"].mean()


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


marg = {}
for col in SERVICE_COLS:
    for val, grp in low.groupby(col):
        n = len(grp); k = int(grp["churned"].sum())
        lo, hi = wilson(k, n)
        marg[(col, val)] = {"n": n, "p": k / n, "lo": lo, "hi": hi,
                            "elevated": lo > baseline}

values_by_col = {c: sorted(low[c].unique()) for c in SERVICE_COLS}
rows = []
for k in range(2, 6):
    for cols in itertools.combinations(SERVICE_COLS, k):
        for vals in itertools.product(*(values_by_col[c] for c in cols)):
            if any(marg[(c, v)]["elevated"] for c, v in zip(cols, vals)):
                continue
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
            if lo <= baseline:
                continue
            pval = binomtest(kch, n, baseline, alternative="two-sided").pvalue
            rows.append({
                "k": k,
                "combination": " & ".join(f"{c}={v}" for c, v in zip(cols, vals)),
                "n": n, "n_churn": kch, "churn_rate": p,
                "ratio_to_baseline": p / baseline,
                "wilson_ci_low": lo, "wilson_ci_high": hi, "p_value": pval,
            })

tab = pd.DataFrame(rows)
if len(tab):
    tab = tab.sort_values("p_value")
    m = len(tab)
    q = (tab["p_value"] * m / pd.Series(range(1, m + 1), index=tab.index))
    tab["q_value_bh"] = q[::-1].cummin()[::-1]
else:
    tab["q_value_bh"] = []

tab.to_csv(os.path.join(OUT, "03b_emergence_exploration.csv"), index=False)
pd.set_option("display.width", 240)
print(f"[explore] baseline={baseline:.6f}; emergent cells found: {len(tab)}")
if len(tab):
    print(tab.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
else:
    print("None: no cell with all constituents non-elevated is statistically above baseline.")
print("\n[done] wrote 03b_emergence_exploration.csv")
