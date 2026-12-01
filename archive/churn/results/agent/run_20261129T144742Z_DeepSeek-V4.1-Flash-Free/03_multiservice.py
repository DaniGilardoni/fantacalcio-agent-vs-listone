"""
03_multiservice.py
Purpose: exhaustive search over combinations of 2..4 service columns
(observed value cells, n >= 30), to confirm whether ANY combination has a
churn rate clearly above baseline while every constituent service value is
NOT clearly above baseline on its own.

"Clearly above" (marginal and cell): two-sided binomial test vs baseline,
Benjamini-Hochberg adjusted p < 0.05 AND Wilson 95% CI lower bound > baseline.

Writes:
  workspace/03_all_combos.csv      (every tested combo cell with stats)
  workspace/03_qualifying.csv      (combos meeting the full screen)
"""
import itertools
import numpy as np
import pandas as pd
from scipy.stats import binomtest
from statsmodels.stats.multitest import multipletests

DATA = "../data/clean.csv"
SEED = 20261129
np.random.seed(SEED)

SERVICE_COLS = [
    "PhoneService", "MultipleLines", "InternetService",
    "OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport",
    "StreamingTV", "StreamingMovies",
]
MIN_CELL_N = 30
ALPHA = 0.05
MAX_SIZE = 6

def wilson_ci(k, n, z=1.959963984540054):
    p = k / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))

df = pd.read_csv(DATA)
low = df[df["tenure"] >= 24].copy()
low["churn01"] = (low["Churn"] == "Yes").astype(int)
baseline = low["churn01"].mean()
print(f"[filter] tenure >= 24: n={len(low)}")
print(f"[baseline] churn_rate={baseline:.6f}")

# Marginal "clearly above" status per (column, value)
marg = {}
for col in SERVICE_COLS:
    for val, grp in low.groupby(col, observed=True):
        n = len(grp); k = int(grp["churn01"].sum())
        lo, hi = wilson_ci(k, n)
        marg[(col, val)] = {
            "rate": k / n, "n": n, "ci_low": lo,
            "p_raw": binomtest(k, n, baseline, alternative="two-sided").pvalue,
        }
mp = pd.DataFrame([{"column": c, "value": v, **s} for (c, v), s in marg.items()])
mp["p_adj"] = multipletests(mp["p_raw"], method="fdr_bh")[1]
mp["clearly_above"] = (mp["p_adj"] < ALPHA) & (mp["ci_low"] > baseline)
for r in mp.itertuples():
    marg[(r.column, r.value)]["clearly_above"] = r.clearly_above
    marg[(r.column, r.value)]["p_adj"] = r.p_adj
mp.to_csv("03_marginals.csv", index=False)

records = []
total_observed = 0
dropped_sparse = 0
for size in range(2, MAX_SIZE + 1):
    for cols in itertools.combinations(SERVICE_COLS, size):
        for vals, grp in low.groupby(list(cols), observed=True):
            total_observed += 1
            n = len(grp); k = int(grp["churn01"].sum())
            if n < MIN_CELL_N:
                dropped_sparse += 1
                continue
            lo, hi = wilson_ci(k, n)
            rec = {"cols": list(cols), "vals": list(vals), "size": size,
                   "n": n, "churn_rate": k / n, "ci_low": lo, "ci_high": hi,
                   "p_raw": binomtest(k, n, baseline, alternative="two-sided").pvalue}
            rec["marg_clear"] = [marg[(c, v)]["clearly_above"]
                                 for c, v in zip(cols, vals)]
            rec["marg_rates"] = [marg[(c, v)]["rate"] for c, v in zip(cols, vals)]
            records.append(rec)

res = pd.DataFrame(records)
print(f"[count] observed combo cells (size 2..{MAX_SIZE}) = {total_observed}")
print(f"[filter] dropped {dropped_sparse} cells with n < {MIN_CELL_N} (too sparse to test)")
print(f"[count] tested combo cells (size 2..{MAX_SIZE}, n>={MIN_CELL_N}) = {len(res)}")
res["p_adj"] = multipletests(res["p_raw"], method="fdr_bh")[1]
res["ratio_to_baseline"] = res["churn_rate"] / baseline
res["all_marg_not_clear"] = res["marg_clear"].apply(lambda x: not any(x))
res["combo"] = res.apply(
    lambda r: "; ".join(f"{c}={v}" for c, v in zip(r["cols"], r["vals"])), axis=1)
res.to_csv("03_all_combos.csv", index=False)
print(f"[write] 03_all_combos.csv rows={len(res)}")

qual = res[(res["p_adj"] < ALPHA) & (res["ci_low"] > baseline)
           & res["all_marg_not_clear"]].sort_values("p_adj")
qual.to_csv("03_qualifying.csv", index=False)
print(f"\n[screen] combos clearly above baseline AND all marginals not clearly above = {len(qual)}")
if len(qual):
    print(qual[["combo", "n", "churn_rate", "ci_low", "ratio_to_baseline", "p_adj"]].to_string(index=False))

print("\n[closest] combos above baseline with all marginals not clearly above, by p_adj:")
near = res[(res["churn_rate"] > baseline) & res["all_marg_not_clear"]].sort_values("p_adj")
print(near[["combo", "n", "churn_rate", "ci_low", "ratio_to_baseline", "p_raw", "p_adj"]].head(15).to_string(index=False))
print("\n[done] 03_multiservice.py")
