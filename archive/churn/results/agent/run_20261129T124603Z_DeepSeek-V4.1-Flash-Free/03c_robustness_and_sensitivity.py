"""
03c_robustness_and_sensitivity.py
Two checks referenced in 04_findings.py's choices_made, saved as tables:

A) Robustness: repeat the emergence search using ALL 16 categorical columns
   (demographics, account, contract, billing, payment + the 9 services),
   subset sizes 2-4, cells with n >= 50. A cell counts only if it is
   statistically above baseline (Wilson CI low > baseline) while every
   constituent value is not (marginal Wilson CI low <= baseline).

B) Sensitivity: if "not clearly above on its own" were instead defined by a
   point-estimate ratio < 1.5, how many cells would qualify (cell must still
   be statistically above baseline and have ratio >= 1.5)?

Outputs:
  workspace/tables/03c_all_columns_emergence.csv
  workspace/tables/03c_ratio_rule_sensitivity.csv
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
ALL_COLS = [
    "gender", "SeniorCitizen", "Partner", "Dependents",
    "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity",
    "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV",
    "StreamingMovies", "Contract", "PaperlessBilling", "PaymentMethod",
]
MIN_N = 50

df = pd.read_csv(DATA)
low = df[df["tenure"] >= 24].copy()
low["churned"] = (low["Churn"] == "Yes").astype(int)
baseline = low["churned"].mean()


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def marginal(cols):
    out = {}
    for c in cols:
        for v, g in low.groupby(c):
            n = len(g); k = int(g["churned"].sum())
            lo, hi = wilson(k, n)
            out[(c, v)] = {"n": n, "p": k / n, "lo": lo, "hi": hi}
    return out


def scan(cols, max_k, min_n=MIN_N):
    marg = marginal(cols)
    vals = {c: sorted(low[c].unique()) for c in cols}
    rows = []
    for k in range(2, max_k + 1):
        for cs in itertools.combinations(cols, k):
            for vv in itertools.product(*(vals[c] for c in cs)):
                m = pd.Series(True, index=low.index)
                for c, v in zip(cs, vv):
                    m &= (low[c] == v)
                g = low[m]
                n = len(g)
                if n < min_n:
                    continue
                kch = int(g["churned"].sum())
                p = kch / n
                lo, hi = wilson(kch, n)
                pv = binomtest(kch, n, baseline, alternative="two-sided").pvalue
                rows.append({
                    "k": k,
                    "combination": " & ".join(f"{c}={v}" for c, v in zip(cs, vv)),
                    "n": n, "n_churn": kch, "churn_rate": p,
                    "ratio_to_baseline": p / baseline,
                    "wilson_ci_low": lo, "wilson_ci_high": hi, "p_value": pv,
                    "constituent_marginal_ratios": "; ".join(
                        f"{c}={v}:{marg[(c, v)]['p'] / baseline:.4f}"
                        for c, v in zip(cs, vv)
                    ),
                    "all_constituents_ci_not_above": all(
                        marg[(c, v)]["lo"] <= baseline for c, v in zip(cs, vv)
                    ),
                    "all_constituents_ratio_below_1.5": all(
                        marg[(c, v)]["p"] / baseline < 1.5 for c, v in zip(cs, vv)
                    ),
                })
    return pd.DataFrame(rows)


# ---- A) robustness: all 16 columns ----
rob = scan(ALL_COLS, max_k=4)
rob_emergent = rob[
    rob["all_constituents_ci_not_above"]
    & (rob["wilson_ci_low"] > baseline)
]
rob_emergent.to_csv(os.path.join(OUT, "03c_all_columns_emergence.csv"), index=False)
print(f"[A] all-columns scan: {len(rob)} cells tested; "
      f"emergent cells = {len(rob_emergent)}")

# ---- B) sensitivity: ratio < 1.5 rule ----
sens = scan(SERVICE_COLS, max_k=3)
sens_qual = sens[
    sens["all_constituents_ratio_below_1.5"]
    & (sens["wilson_ci_low"] > baseline)
    & (sens["ratio_to_baseline"] >= 1.5)
].sort_values("ratio_to_baseline", ascending=False)
sens_qual.to_csv(os.path.join(OUT, "03c_ratio_rule_sensitivity.csv"), index=False)
print(f"[B] ratio-rule sensitivity: qualifying cells = {len(sens_qual)}")
if len(sens_qual):
    r = sens_qual.iloc[0]
    print(f"    top = {r['combination']} n={r['n']} ratio={r['ratio_to_baseline']:.3f}")
print("\n[done] wrote 03c_all_columns_emergence.csv, 03c_ratio_rule_sensitivity.csv")
