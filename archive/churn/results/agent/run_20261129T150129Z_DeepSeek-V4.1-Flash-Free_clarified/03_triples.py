"""03_triples.py

Search over triples of service values in the low-risk group.

Two interaction tests per triple cell:
  A) cell indicator beyond the three additive main effects
     M0: x1+x2+x3 ; M1: M0+x123
  B) cell indicator beyond main effects AND all three pairwise products
     M0: x1+x2+x3+x12+x13+x23 ; M1: M0+x123   (genuine 3-way synergy)

Outputs:
  workspace/table_05_all_triple_cells.csv
"""

import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import binomtest, chi2

RNG_SEED = 20261129
np.random.seed(RNG_SEED)

ROOT = Path(__file__).resolve().parents[1]
WS = ROOT / "workspace"
df = pd.read_csv(ROOT / "data" / "clean.csv")
df["churn"] = (df["Churn"].str.strip() == "Yes").astype(int)
low = df[df["tenure"] >= 24].copy()
y = low["churn"].to_numpy()
baseline = float(y.mean())
n_low = len(low)
with open(WS / "meta.json") as f:
    meta = json.load(f)
SERVICE_COLS = meta["service_cols"]

MIN_N = 30


def wilson(k, n, z=1.959963984540054):
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def bh(pvals):
    p = np.asarray(pvals, dtype=float)
    out = np.full_like(p, np.nan)
    ok = ~np.isnan(p)
    pv = p[ok]
    m = len(pv)
    order = np.argsort(pv)
    adj = pv[order] * m / np.arange(1, m + 1)
    adj = np.minimum.accumulate(adj[::-1])[::-1]
    tmp = np.empty(m)
    tmp[order] = np.clip(adj, 0, 1)
    out[ok] = tmp
    return out


def fit_llf(y, X):
    return sm.GLM(y, X, family=sm.families.Binomial()).fit().llf


rows = []
for cols in combinations(SERVICE_COLS, 3):
    vlists = [[v for v, n in low[c].value_counts().items() if n >= MIN_N]
              for c in cols]
    for vals in np.array(np.meshgrid(*vlists)).T.reshape(-1, len(cols)):
        xs = [(low[c] == v).to_numpy().astype(float)
              for c, v in zip(cols, vals)]
        cell = np.all(np.column_stack(xs), axis=1)
        n = int(cell.sum())
        if n < MIN_N:
            continue
        if any(x.sum() < MIN_N for x in xs):
            continue
        k = int(y[cell].sum())
        x1, x2, x3 = xs
        x12, x13, x23 = x1 * x2, x1 * x3, x2 * x3
        x123 = x12 * x3
        one = np.ones(n_low)
        X0a = np.column_stack([one, x1, x2, x3])
        X1 = np.column_stack([one, x1, x2, x3, x123])
        X0b = np.column_stack([one, x1, x2, x3, x12, x13, x23])
        if np.linalg.matrix_rank(X0a) < X0a.shape[1]:
            continue
        if np.linalg.matrix_rank(X0b) < X0b.shape[1]:
            continue
        if np.linalg.matrix_rank(X1) < X1.shape[1]:
            continue
        try:
            ll0a = fit_llf(y, X0a)
            ll0b = fit_llf(y, X0b)
            ll1 = fit_llf(y, X1)
        except Exception:
            continue
        p_a = float(chi2.sf(max(0.0, 2 * (ll1 - ll0a)), 1))
        p_b = float(chi2.sf(max(0.0, 2 * (ll1 - ll0b)), 1))
        coef = sm.GLM(y, X1, family=sm.families.Binomial()).fit().params[-1]
        if coef <= 0:
            p_a = 1 - p_a / 2
            p_b = 1 - p_b / 2
        else:
            p_a /= 2
            p_b /= 2
        lo, hi = wilson(k, n)
        p_base = float(binomtest(k, n, baseline,
                                 alternative="greater").pvalue)
        rows.append({
            "cols": "|".join(cols),
            "vals": "|".join(map(str, vals)),
            "n": n, "churns": k, "churn_rate": k / n,
            "ratio_to_baseline": (k / n) / baseline,
            "ci_low": lo, "ci_high": hi,
            "p_interaction_main": p_a,
            "p_interaction_pairwise": p_b,
            "p_vs_baseline": p_base,
        })

res = pd.DataFrame(rows)
print(f"[triples] tested {len(res)} cells")
res["p_main_bh"] = bh(res["p_interaction_main"])
res["p_pair_bh"] = bh(res["p_interaction_pairwise"])
res["p_base_bh"] = bh(res["p_vs_baseline"])
res.to_csv(WS / "table_05_all_triple_cells.csv", index=False)

pd.set_option("display.width", 320)
pd.set_option("display.max_rows", 60)
print("\n[triples] top 15 by 3-way synergy beyond pairwise (BH):")
print(res.sort_values("p_pair_bh").head(15)[
    ["cols", "vals", "n", "churn_rate", "ratio_to_baseline", "ci_low",
     "ci_high", "p_main_bh", "p_pair_bh", "p_base_bh"]]
    .to_string(index=False, float_format=lambda x: f"{x:.4f}"))

print("\n[triples] cells above baseline (ci_low>baseline) and p_base_bh<0.05, "
      "sorted by 3-way synergy:")
q = res[(res.ci_low > baseline) & (res.p_base_bh < 0.05)]
print(f"{len(q)} such cells")
print(q.sort_values("p_pair_bh").head(20)[
    ["cols", "vals", "n", "churn_rate", "ratio_to_baseline", "ci_low",
     "p_main_bh", "p_pair_bh"]]
    .to_string(index=False, float_format=lambda x: f"{x:.4f}"))
