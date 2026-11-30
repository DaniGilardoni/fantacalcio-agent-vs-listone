"""
04_robustness.py
Purpose: robustness checks on the "no qualifying combination" conclusion.

Check A: add-on services only (exclude PhoneService, MultipleLines,
         InternetService). Pairs/triples of add-on values.
Check B: restrict to internet users (InternetService != "No") and use
         Yes/No add-on values only.
Check C: one-sided binomial tests (H1: cell > baseline) instead of two-sided.
Check D: no BH correction (raw p < 0.05).
Check E: looser marginal rule: marginal "not clearly above" if raw p >= 0.05
         OR marginal churn <= baseline (no CI requirement).

Writes: workspace/04_robustness_summary.csv
"""
import itertools
import numpy as np
import pandas as pd
from scipy.stats import binomtest
from statsmodels.stats.multitest import multipletests

DATA = "../data/clean.csv"
np.random.seed(20261129)
ALPHA = 0.05
MIN_N = 30

ADDONS = ["OnlineSecurity", "OnlineBackup", "DeviceProtection",
          "TechSupport", "StreamingTV", "StreamingMovies"]
ALL_SERVICES = ["PhoneService", "MultipleLines", "InternetService"] + ADDONS

def wilson(k, n, z=1.959963984540054):
    p = k / n; den = 1 + z*z/n
    c = (p + z*z/(2*n))/den
    h = z*np.sqrt(p*(1-p)/n + z*z/(4*n*n))/den
    return max(0.0, c-h), min(1.0, c+h)

df = pd.read_csv(DATA)
low = df[df["tenure"] >= 24].copy()
low["churn01"] = (low["Churn"] == "Yes").astype(int)
base = low["churn01"].mean()
print(f"[baseline] n={len(low)} rate={base:.6f}")

def marginals(data, cols, one_sided=False, correct=True):
    out = {}
    rows = []
    for c in cols:
        for v, g in data.groupby(c, observed=True):
            n = len(g); k = int(g["churn01"].sum())
            lo, _ = wilson(k, n)
            p = binomtest(k, n, base, alternative=("greater" if one_sided else "two-sided")).pvalue
            rows.append({"column": c, "value": v, "n": n, "rate": k/n,
                         "ci_low": lo, "p": p})
    m = pd.DataFrame(rows)
    m["p_adj"] = multipletests(m["p"], method="fdr_bh")[1] if correct else m["p"]
    for r in m.itertuples():
        out[(r.column, r.value)] = {"rate": r.rate, "ci_low": r.ci_low,
                                    "p_adj": r.p_adj}
    return out

def scan(data, cols, max_size, one_sided=False, correct=True, loose_marg=False):
    mm = marginals(data, cols, one_sided, correct)
    # define marginal "clear" status
    for k, s in mm.items():
        s["clear"] = (s["p_adj"] < ALPHA) and (s["ci_low"] > base)
        if loose_marg:
            s["clear"] = (s["rate"] > base) and (s["p_adj"] < ALPHA)
    recs = []
    for size in range(2, max_size + 1):
        for cs in itertools.combinations(cols, size):
            for vals, g in data.groupby(list(cs), observed=True):
                n = len(g)
                if n < MIN_N:
                    continue
                k = int(g["churn01"].sum())
                lo, _ = wilson(k, n)
                p = binomtest(k, n, base, alternative=("greater" if one_sided else "two-sided")).pvalue
                recs.append({"cols": cs, "vals": vals, "n": n,
                             "rate": k/n, "ci_low": lo, "p": p,
                             "marg_clear": [mm[(c, v)]["clear"] for c, v in zip(cs, vals)]})
    r = pd.DataFrame(recs)
    r["p_adj"] = multipletests(r["p"], method="fdr_bh")[1] if correct else r["p"]
    r["all_not_clear"] = r["marg_clear"].apply(lambda x: not any(x))
    qual = r[(r["p_adj"] < ALPHA) & (r["ci_low"] > base) & r["all_not_clear"]]
    return r, qual

def label(r):
    return "; ".join(f"{c}={v}" for c, v in zip(r["cols"], r["vals"]))

scenarios = [
    ("A add-on only, two-sided, BH", ADDONS, 3, False, True, False),
    ("C all services, one-sided, BH", ALL_SERVICES, 4, True, True, False),
    ("D all services, two-sided, no BH", ALL_SERVICES, 4, False, False, False),
    ("E all services, loose marginal, BH", ALL_SERVICES, 4, False, True, True),
]

summary = []
for name, cols, mx, one, corr, loose in scenarios:
    r, q = scan(low, cols, mx, one, corr, loose)
    print(f"\n=== {name}: tested={len(r)}  qualifying={len(q)} ===")
    if len(q):
        print(q.assign(combo=q.apply(label, axis=1))[["combo","n","rate","ci_low","p_adj"]].sort_values("p_adj").to_string(index=False))
    else:
        near = r[(r["rate"] > base) & r["all_not_clear"]].sort_values("p_adj").head(3)
        print("closest (above baseline, all marginals not clear):")
        if len(near):
            print(near.assign(combo=near.apply(label, axis=1))[["combo","n","rate","ci_low","p","p_adj"]].to_string(index=False))
    summary.append({"scenario": name, "tested": len(r), "qualifying": len(q)})

# Check B: internet users only
iu = low[low["InternetService"] != "No"].copy()
print(f"\n[check B] internet users: n={len(iu)}  baseline={iu['churn01'].mean():.6f}")
r, q = scan(iu, ADDONS, 3, False, True, False)
print(f"[check B] add-on combos among internet users: tested={len(r)} qualifying={len(q)}")
if len(q):
    print(q.assign(combo=q.apply(label, axis=1))[["combo","n","rate","ci_low","p_adj"]].to_string(index=False))
summary.append({"scenario": "B internet users add-ons, two-sided, BH",
                "tested": len(r), "qualifying": len(q)})

pd.DataFrame(summary).to_csv("04_robustness_summary.csv", index=False)
print("\n[write] 04_robustness_summary.csv")
print(pd.DataFrame(summary).to_string(index=False))
print("\n[done] 04_robustness.py")
