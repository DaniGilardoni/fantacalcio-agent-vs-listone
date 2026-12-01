"""
02_pairs.py
Purpose: enumerate all pairwise combinations of service values among
low-risk customers (tenure >= 24), compute churn rate, 95% Wilson CI,
two-sided binomial test vs the low-risk baseline, Benjamini-Hochberg
adjusted p-values, and each constituent value's marginal status.

Writes:
  workspace/02_marginals_tests.csv   (marginal tests, BH-adjusted)
  workspace/02_pair_cells.csv        (all observed pair cells + stats)
  workspace/02_candidate_pairs.csv   (cells meeting the screening rule)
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
MIN_CELL_N = 30          # minimum cell size to test a combination
ALPHA = 0.05             # significance level after BH correction

def wilson_ci(k, n, z=1.959963984540054):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))

df = pd.read_csv(DATA)
low = df[df["tenure"] >= 24].copy()
low["churn01"] = (low["Churn"] == "Yes").astype(int)
baseline = low["churn01"].mean()
n_low = len(low)
print(f"[filter] tenure >= 24: n={n_low} (dropped {len(df)-n_low} rows)")
print(f"[baseline] churn_rate={baseline:.6f}")

# ---------------- Marginal tests (per service value) -----------------------
marg = []
for col in SERVICE_COLS:
    for val, grp in low.groupby(col, observed=True):
        n = len(grp); k = int(grp["churn01"].sum()); p = k / n
        test = binomtest(k, n, baseline, alternative="two-sided")
        lo, hi = wilson_ci(k, n)
        marg.append({"column": col, "value": val, "n": n, "churn_rate": p,
                     "ci_low": lo, "ci_high": hi, "p_raw": test.pvalue})
marg = pd.DataFrame(marg)
marg["p_adj"] = multipletests(marg["p_raw"], method="fdr_bh")[1]
marg["above_baseline"] = marg["churn_rate"] > baseline
marg["clearly_above"] = (
    (marg["p_adj"] < ALPHA) & (marg["ci_low"] > baseline)
)
marg.to_csv("02_marginals_tests.csv", index=False)
print(f"\n[write] 02_marginals_tests.csv rows={len(marg)}")
print(marg.sort_values(["column", "value"]).to_string(index=False))

# ---------------- All pairwise cells --------------------------------------
cells = []
for c1, c2 in itertools.combinations(SERVICE_COLS, 2):
    for (v1, v2), grp in low.groupby([c1, c2], observed=True):
        n = len(grp); k = int(grp["churn01"].sum()); p = k / n
        lo, hi = wilson_ci(k, n)
        cells.append({"col1": c1, "val1": v1, "col2": c2, "val2": v2,
                      "n": n, "churn_rate": p, "ci_low": lo, "ci_high": hi})
cells = pd.DataFrame(cells)
print(f"\n[count] observed pair cells = {len(cells)}")

# Test only cells with n >= MIN_CELL_N (log the drop reason)
testable = cells[cells["n"] >= MIN_CELL_N].copy()
print(f"[filter] n >= {MIN_CELL_N}: testing {len(testable)} of {len(cells)} "
      f"cells (dropped {len(cells)-len(testable)} sparse cells)")
testable["p_raw"] = [
    binomtest(int(round(r.churn_rate * r.n)), int(r.n), baseline,
              alternative="two-sided").pvalue
    for r in testable.itertuples()
]
testable["p_adj"] = multipletests(testable["p_raw"], method="fdr_bh")[1]
testable["ratio_to_baseline"] = testable["churn_rate"] / baseline

# Marginal status of each constituent value
mkey = {(r.column, r.value): (r.churn_rate, r.p_adj, r.clearly_above)
        for r in marg.itertuples()}
def mstat(col, val):
    return mkey[(col, val)]

testable["marg1_rate"] = [mstat(c, v)[0] for c, v in zip(testable.col1, testable.val1)]
testable["marg1_adjp"] = [mstat(c, v)[1] for c, v in zip(testable.col1, testable.val1)]
testable["marg1_clear"] = [mstat(c, v)[2] for c, v in zip(testable.col1, testable.val1)]
testable["marg2_rate"] = [mstat(c, v)[0] for c, v in zip(testable.col2, testable.val2)]
testable["marg2_adjp"] = [mstat(c, v)[1] for c, v in zip(testable.col2, testable.val2)]
testable["marg2_clear"] = [mstat(c, v)[2] for c, v in zip(testable.col2, testable.val2)]

testable.to_csv("02_pair_cells.csv", index=False)
print(f"[write] 02_pair_cells.csv rows={len(testable)}")

# Screening rule: cell clearly above baseline, BOTH marginals not clearly above
cand = testable[
    (testable["p_adj"] < ALPHA)
    & (testable["ci_low"] > baseline)
    & (~testable["marg1_clear"])
    & (~testable["marg2_clear"])
].copy()
cand = cand.sort_values("p_adj")
cand.to_csv("02_candidate_pairs.csv", index=False)
print(f"\n[screen] candidate pairs (cell significant + both marginals not) = {len(cand)}")
if len(cand):
    print(cand[["col1", "val1", "col2", "val2", "n", "churn_rate",
                "ci_low", "ratio_to_baseline", "p_raw", "p_adj",
                "marg1_rate", "marg1_adjp", "marg2_rate", "marg2_adjp"]]
          .to_string(index=False))

print("\n[top] all pair cells by p_adj (n>=30):")
print(testable.sort_values("p_adj").head(25)[
    ["col1", "val1", "col2", "val2", "n", "churn_rate", "ci_low",
     "ratio_to_baseline", "p_adj", "marg1_clear", "marg2_clear"]
].to_string(index=False))
print("\n[done] 02_pairs.py")
