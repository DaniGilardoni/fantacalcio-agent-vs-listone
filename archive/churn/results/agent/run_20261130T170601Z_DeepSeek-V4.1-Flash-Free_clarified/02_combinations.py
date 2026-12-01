"""02_combinations.py

Systematic search over combinations of 2 and 3 service values in the
low-risk group (tenure >= 24). For every cell we compute:

  * n, churn rate, Wilson 95% CI
  * one-sided binomial test vs the low-risk baseline
  * expected churn under a logistic main-effects model of the cell's own
    service columns (i.e. what the parts predict together)
  * one-sided binomial test of observed vs that main-effects expectation
  * likelihood-ratio test for interaction among the involved columns

Structural values "No internet service" and "No phone service" are dropped
from candidate values: they are duplicates of InternetService=No /
PhoneService=No and would create tautological combinations.

When internet add-ons are involved, models are fitted on internet subscribers
only (InternetService != "No"), because add-on "No internet service" is
perfectly collinear with InternetService=No. When MultipleLines is involved,
models are fitted on phone subscribers only (PhoneService == "Yes").

Writes:
  workspace/t03_pair_cells.csv
  workspace/t04_triple_cells.csv
  workspace/t05_search_summary.csv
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
NMIN = 40          # minimum cell size considered
ALPHA = 0.05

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
n_base = len(low)
print(f"Rows loaded: {len(df)}; low-risk tenure>=24: {n_base} (dropped {len(df)-n_base}); "
      f"baseline churn {baseline:.6f}")

candidates = {}
for col in SERVICE_COLS:
    vals = [v for v in low[col].unique() if v not in STRUCTURAL_VALUES]
    candidates[col] = sorted(vals)
    print(f"{col}: candidate values {candidates[col]}")


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def marginal_stats(col, val):
    g = low[low[col] == val]["churn"]
    n = len(g)
    k = int(g.sum())
    p = k / n if n else np.nan
    pv = binomtest(k, n, baseline, alternative="greater").pvalue if n else np.nan
    return n, p, p / baseline, pv


def model_population(cols):
    """Rows on which the involved service columns are all identifiable."""
    d = low
    if set(cols) & set(INTERNET_ADDONS):
        d = d[d["InternetService"] != "No"]
    if "MultipleLines" in cols:
        d = d[d["PhoneService"] == "Yes"]
    return d


def main_effects_expected(combo):
    """Predicted probability for the cell from a logistic main-effects model
    of the involved columns, fitted on the relevant population."""
    cols = sorted({c for c, _ in combo})
    d = model_population(cols)
    varying = [c for c in cols if d[c].nunique() > 1]
    if not varying:
        # Every involved column is fixed in the population; expected = its rate.
        return float(d["churn"].mean())
    formula = "churn ~ " + " + ".join(f'C({c})' for c in varying)
    try:
        model = smf.glm(formula, data=d, family=sm.families.Binomial()).fit()
        new = pd.DataFrame([{c: v for c, v in combo}])
        return float(model.predict(new).iloc[0])
    except Exception:
        return np.nan


def interaction_p(combo):
    """LRT on the relevant population: main effects vs all interactions
    among the varying involved columns."""
    cols = sorted({c for c, _ in combo})
    d = model_population(cols)
    varying = [c for c in cols if d[c].nunique() > 1]
    if len(varying) < 2:
        return np.nan
    main = " + ".join(f'C({c})' for c in varying)
    try:
        m0 = smf.glm(f"churn ~ {main}", data=d, family=sm.families.Binomial()).fit()
        m1 = smf.glm(f"churn ~ {main} + " + " * ".join(f'C({c})' for c in varying),
                     data=d, family=sm.families.Binomial()).fit()
        stat = m0.deviance - m1.deviance
        df_diff = len(m1.params) - len(m0.params)
        if df_diff <= 0 or stat < 0:
            return np.nan
        return float(chi2.sf(stat, df_diff))
    except Exception:
        return np.nan


def evaluate(combo):
    mask = np.ones(len(low), dtype=bool)
    for col, val in combo:
        mask &= (low[col] == val).values
    sub = low.loc[mask]
    n = len(sub)
    if n < NMIN:
        return None
    k = int(sub["churn"].sum())
    p = k / n
    lo, hi = wilson(k, n)
    p_base = binomtest(k, n, baseline, alternative="greater").pvalue
    exp = main_effects_expected(combo)
    p_exp = binomtest(k, n, exp, alternative="greater").pvalue if np.isfinite(exp) else np.nan
    inter = interaction_p(combo)
    mstats = {col: marginal_stats(col, val) for col, val in combo}
    m_ratios = [mstats[c][2] for c, _ in combo]
    m_ps = [mstats[c][3] for c, _ in combo]
    return {
        "combination": ";".join(f"{c}={v}" for c, v in combo),
        "n_cell": n,
        "churn_rate": p,
        "ratio_to_baseline": p / baseline,
        "ci_low": lo,
        "ci_high": hi,
        "p_vs_baseline_onesided": p_base,
        "expected_main_effects": exp,
        "ratio_obs_to_expected": p / exp if np.isfinite(exp) and exp > 0 else np.nan,
        "p_vs_expected_onesided": p_exp,
        "lrt_interaction_p": inter,
        "min_marginal_ratio": min(m_ratios),
        "max_marginal_ratio": max(m_ratios),
        "min_marginal_p": min(m_ps),
        "max_marginal_p": max(m_ps),
        "marginals": ";".join(
            f"{c}={v}:n{mstats[c][0]},r{mstats[c][1]:.3f},ratio{mstats[c][2]:.2f},p{mstats[c][3]:.3g}"
            for c, v in combo),
    }


def enumerate_combos(k):
    out = []
    for cols in itertools.combinations(SERVICE_COLS, k):
        for vals in itertools.product(*[candidates[c] for c in cols]):
            out.append(list(zip(cols, vals)))
    return out


for k, fname in [(2, "t03_pair_cells.csv"), (3, "t04_triple_cells.csv")]:
    combos = enumerate_combos(k)
    print(f"\nEnumerated {len(combos)} {k}-way value combinations "
          f"(dropped structurally impossible cells / n<{NMIN})")
    rows = [r for r in (evaluate(c) for c in combos) if r is not None]
    tab = pd.DataFrame(rows)
    tab = tab.sort_values("p_vs_expected_onesided").reset_index(drop=True)
    tab.to_csv(os.path.join(HERE, fname), index=False)
    print(f"Kept {len(tab)} cells with n>={NMIN} -> {fname}")

pairs = pd.read_csv(os.path.join(HERE, "t03_pair_cells.csv"))
triples = pd.read_csv(os.path.join(HERE, "t04_triple_cells.csv"))
allc = pd.concat([pairs.assign(order=2), triples.assign(order=3)], ignore_index=True)

# Primary rule: combo clearly above baseline, adds risk beyond its parts
# (observed > expected, one-sided p <= .05, interaction p <= .05), and
# every part is not clearly elevated on its own (one-sided marginal p >= .05).
base_ok = (allc["ratio_to_baseline"] > 1) & (allc["p_vs_baseline_onesided"] <= ALPHA)
beyond_parts = (allc["ratio_obs_to_expected"] > 1) & (allc["p_vs_expected_onesided"] <= ALPHA) \
    & (allc["lrt_interaction_p"] <= ALPHA)
parts_flat = allc["min_marginal_p"] >= ALPHA

summary = allc[base_ok & beyond_parts & parts_flat].sort_values("p_vs_expected_onesided")
summary.to_csv(os.path.join(HERE, "t05_search_summary.csv"), index=False)
print(f"\nPrimary candidates (all parts not individually elevated): {len(summary)}")
cols_show = ["combination", "order", "n_cell", "churn_rate", "ratio_to_baseline",
             "ci_low", "p_vs_baseline_onesided", "expected_main_effects",
             "ratio_obs_to_expected", "p_vs_expected_onesided", "lrt_interaction_p",
             "max_marginal_ratio", "max_marginal_p"]
print(summary[cols_show].to_string(index=False))

print("\nTop 20 cells by observed/expected ratio (any marginal elevation allowed):")
relaxed = allc[(allc["ratio_to_baseline"] > 1) & (allc["p_vs_baseline_onesided"] <= ALPHA)
               & (allc["p_vs_expected_onesided"] <= ALPHA)]
print(relaxed.sort_values("ratio_obs_to_expected", ascending=False).head(20)[cols_show].to_string(index=False))
