"""03_high_order.py

Robustness check: extend the cell search to 4- and 5-service combinations,
and report the strongest super-additive cells with Benjamini-Hochberg
adjustment over every cell tested (2- to 5-way).

Writes:
  workspace/t06_high_order_cells.csv
  workspace/t07_bh_all_cells.csv
"""
import os
import itertools
import warnings
import numpy as np
import pandas as pd
from scipy.stats import binomtest, chi2
import statsmodels.api as sm
import statsmodels.formula.api as smf

warnings.filterwarnings("ignore")

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data", "clean.csv")
NMIN = 40
SERVICE_COLS = [
    "PhoneService", "MultipleLines", "InternetService",
    "OnlineSecurity", "OnlineBackup", "DeviceProtection",
    "TechSupport", "StreamingTV", "StreamingMovies",
]
INTERNET_ADDONS = [
    "OnlineSecurity", "OnlineBackup", "DeviceProtection",
    "TechSupport", "StreamingTV", "StreamingMovies",
]
STRUCTURAL_VALUES = {"No internet service", "No phone service"}

df = pd.read_csv(DATA)
low = df[df["tenure"] >= 24].copy()
low["churn"] = (low["Churn"] == "Yes").astype(int)
baseline = low["churn"].mean()

candidates = {c: sorted([v for v in low[c].unique() if v not in STRUCTURAL_VALUES])
              for c in SERVICE_COLS}


def wilson(k, n, z=1.959963984540054):
    p = k / n
    den = 1 + z * z / n
    ctr = (p + z * z / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, ctr - half), min(1.0, ctr + half)


def marginal(col, val):
    g = low[low[col] == val]["churn"]
    n, k = len(g), int(g.sum())
    p = k / n
    return n, p, p / baseline, binomtest(k, n, baseline, alternative="greater").pvalue


def model_population(cols):
    d = low
    if set(cols) & set(INTERNET_ADDONS):
        d = d[d["InternetService"] != "No"]
    if "MultipleLines" in cols:
        d = d[d["PhoneService"] == "Yes"]
    return d


def expected_and_interaction(combo):
    cols = sorted({c for c, _ in combo})
    d = model_population(cols)
    varying = [c for c in cols if d[c].nunique() > 1]
    if not varying:
        return float(d["churn"].mean()), np.nan
    main = " + ".join(f"C({c})" for c in varying)
    try:
        m0 = smf.glm(f"churn ~ {main}", data=d, family=sm.families.Binomial()).fit()
        new = pd.DataFrame([{c: v for c, v in combo}])
        exp = float(m0.predict(new).iloc[0])
    except Exception:
        return np.nan, np.nan
    inter = np.nan
    if len(varying) >= 2:
        try:
            m1 = smf.glm(f"churn ~ {main} + " + " * ".join(f"C({c})" for c in varying),
                         data=d, family=sm.families.Binomial()).fit()
            stat = m0.deviance - m1.deviance
            dfd = len(m1.params) - len(m0.params)
            if dfd > 0 and stat >= 0:
                inter = float(chi2.sf(stat, dfd))
        except Exception:
            pass
    return exp, inter


def evaluate(combo):
    m = np.ones(len(low), dtype=bool)
    for c, v in combo:
        m &= (low[c] == v).values
    g = low[m]
    n = len(g)
    if n < NMIN:
        return None
    k = int(g["churn"].sum())
    p = k / n
    lo, hi = wilson(k, n)
    exp, inter = expected_and_interaction(combo)
    ms = {c: marginal(c, v) for c, v in combo}
    mps = [ms[c][3] for c, _ in combo]
    mrs = [ms[c][2] for c, _ in combo]
    return {
        "order": len(combo),
        "combination": ";".join(f"{c}={v}" for c, v in combo),
        "n_cell": n,
        "churn_rate": p,
        "ratio_to_baseline": p / baseline,
        "ci_low": lo,
        "ci_high": hi,
        "p_vs_baseline_onesided": binomtest(k, n, baseline, alternative="greater").pvalue,
        "expected_main_effects": exp,
        "ratio_obs_to_expected": p / exp if np.isfinite(exp) and exp > 0 else np.nan,
        "p_vs_expected_onesided": binomtest(k, n, exp, alternative="greater").pvalue
        if np.isfinite(exp) else np.nan,
        "lrt_interaction_p": inter,
        "min_marginal_p": min(mps),
        "max_marginal_ratio": max(mrs),
    }


rows = []
for k in (2, 3, 4, 5):
    combos = []
    for cols in itertools.combinations(SERVICE_COLS, k):
        combos.extend(list(zip(cols, vals))
                      for vals in itertools.product(*[candidates[c] for c in cols]))
    kept = [r for r in (evaluate(c) for c in combos) if r is not None]
    print(f"{k}-way: enumerated {len(combos)} value combinations, kept {len(kept)} with n>={NMIN}")
    rows.extend(kept)

tab = pd.DataFrame(rows)
tab["q_vs_expected_bh"] = np.nan
p = tab["p_vs_expected_onesided"].values
ok = np.isfinite(p)
order = np.argsort(p[ok])
rank = np.arange(1, ok.sum() + 1)
q = p[ok][order] * ok.sum() / rank
q = np.minimum.accumulate(q[::-1])[::-1]
tab.loc[np.flatnonzero(ok)[order], "q_vs_expected_bh"] = q

tab.sort_values("p_vs_expected_onesided").to_csv(
    os.path.join(HERE, "t06_high_order_cells.csv"), index=False)

# Only cells that are themselves above baseline with a positive residual.
cand = tab[(tab["ratio_to_baseline"] > 1) & (tab["ratio_obs_to_expected"] > 1)
           & (tab["p_vs_baseline_onesided"] <= 0.05)]
cand = cand.sort_values("p_vs_expected_onesided")
cand.to_csv(os.path.join(HERE, "t07_bh_all_cells.csv"), index=False)

pd.set_option("display.width", 320)
pd.set_option("display.max_columns", 40)
show = ["order", "combination", "n_cell", "churn_rate", "ratio_to_baseline",
        "ci_low", "p_vs_baseline_onesided", "expected_main_effects",
        "ratio_obs_to_expected", "p_vs_expected_onesided", "q_vs_expected_bh",
        "lrt_interaction_p", "min_marginal_p", "max_marginal_ratio"]
print("\nCells above baseline with positive super-additive residual, sorted by p:")
print(cand.head(25)[show].to_string(index=False))
print("\nAny with BH q < 0.05:", int((cand["q_vs_expected_bh"] < 0.05).sum()))
