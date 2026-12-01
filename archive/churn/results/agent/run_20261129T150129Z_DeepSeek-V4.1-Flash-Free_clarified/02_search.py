"""02_search.py

Exhaustive search over pairs of service values within the low-risk group
(tenure >= 24).

For each candidate cell (ColumnA=ValueA, ColumnB=ValueB) we test whether the
cell's churn rate is higher than its two parts predict together.

Model ("parts predict together"):
    X1 = 1[ColumnA == ValueA]
    X2 = 1[ColumnB == ValueB]
    M0: logit P(churn) = b0 + b1*X1 + b2*X2        (additive parts)
    M1: M0 + b12*X1*X2                              (cell-specific excess)

The interaction b12 is tested with a likelihood-ratio test (1 df). The
predicted cell churn under M0 is the "parts" prediction. Cells where the two
indicators are identical (structurally nested, e.g. two add-ons both equal to
"No internet service") are not identifiable and are skipped.

We also test each cell against the low-risk baseline with a one-sided exact
binomial test.

Outputs:
  workspace/table_03_all_pair_cells.csv   (every tested cell)
  workspace/table_04_pair_candidates.csv  (cells passing all criteria)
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

MIN_N = 30          # minimum cell size to test
ALPHA = 0.05        # FDR threshold


def wilson(k, n, z=1.959963984540054):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def bh(pvals):
    """Benjamini-Hochberg adjusted p-values (NaN-safe)."""
    p = np.asarray(pvals, dtype=float)
    out = np.full_like(p, np.nan)
    ok = ~np.isnan(p)
    pv = p[ok]
    m = len(pv)
    order = np.argsort(pv)
    ranked = pv[order]
    adj = ranked * m / np.arange(1, m + 1)
    adj = np.minimum.accumulate(adj[::-1])[::-1]
    adj = np.clip(adj, 0, 1)
    tmp = np.empty(m)
    tmp[order] = adj
    out[ok] = tmp
    return out


rows = []
for ca, cb in combinations(SERVICE_COLS, 2):
    va_list = [v for v, n in low[ca].value_counts().items() if n >= MIN_N]
    vb_list = [v for v, n in low[cb].value_counts().items() if n >= MIN_N]
    for va in va_list:
        for vb in vb_list:
            x1 = (low[ca] == va).to_numpy().astype(float)
            x2 = (low[cb] == vb).to_numpy().astype(float)
            cell = (x1 * x2).astype(bool)
            n = int(cell.sum())
            if n < MIN_N:
                continue
            k = int(y[cell].sum())
            # need both parts present and both non-constant
            if x1.sum() < MIN_N or x2.sum() < MIN_N:
                continue
            # skip nested / identical indicators and degenerate interaction
            x12 = x1 * x2
            design = np.column_stack([np.ones(n_low), x1, x2, x12])
            if np.linalg.matrix_rank(design) < 4:
                continue
            if x12.sum() < MIN_N:
                continue
            try:
                m0 = sm.GLM(y, np.column_stack([np.ones(n_low), x1, x2]),
                            family=sm.families.Binomial()).fit()
                m1 = sm.GLM(y, design,
                            family=sm.families.Binomial()).fit()
            except Exception:
                continue
            b12 = m1.params[3]
            if not np.isfinite(b12):
                continue
            lr = max(0.0, 2 * (m1.llf - m0.llf))
            p_two = float(chi2.sf(lr, 1))
            p_inter = p_two / 2 if b12 > 0 else 1 - p_two / 2
            pred0 = float(m0.predict(np.array([[1.0, 1.0, 1.0]]))[0])
            pred1 = float(m1.predict(np.array([[1.0, 1.0, 1.0, 1.0]]))[0])
            p_obs = k / n
            lo, hi = wilson(k, n)
            p_base = float(binomtest(k, n, baseline,
                                     alternative="greater").pvalue)
            rows.append({
                "col_a": ca, "val_a": va,
                "col_b": cb, "val_b": vb,
                "n": n, "churns": k,
                "churn_rate": p_obs,
                "baseline": baseline,
                "ratio_to_baseline": p_obs / baseline,
                "ci_low": lo, "ci_high": hi,
                "pred_additive": pred0,
                "excess_over_pred": p_obs - pred0,
                "ratio_to_pred": p_obs / pred0 if pred0 > 0 else np.nan,
                "interaction_coef": float(b12),
                "lr_stat": lr,
                "p_interaction": p_inter,
                "p_vs_baseline": p_base,
                # marginal elevation of each part (for description)
                "rate_a": float(y[(low[ca] == va).to_numpy()].mean()),
                "rate_b": float(y[(low[cb] == vb).to_numpy()].mean()),
            })

res = pd.DataFrame(rows)
print(f"[search] tested {len(res)} pair cells "
      f"({len(SERVICE_COLS)} service columns, min cell n={MIN_N})")

res["p_interaction_bh"] = bh(res["p_interaction"])
res["p_vs_baseline_bh"] = bh(res["p_vs_baseline"])

# Criteria:
#  (1) interaction positive, BH-adjusted one-sided p < ALPHA
#  (2) observed churn above baseline, BH-adjusted binomial p < ALPHA
#  (3) observed churn > additive prediction
#  (4) Wilson 95% CI lower bound above the baseline ("clearly above")
res["pass_interaction"] = (res["interaction_coef"] > 0) & \
                          (res["p_interaction_bh"] < ALPHA)
res["pass_baseline"] = (res["churn_rate"] > baseline) & \
                       (res["p_vs_baseline_bh"] < ALPHA)
res["pass_clearly_above"] = res["ci_low"] > baseline
res["pass_excess"] = res["churn_rate"] > res["pred_additive"]
res["passes_all"] = (res["pass_interaction"] & res["pass_baseline"] &
                     res["pass_excess"] & res["pass_clearly_above"])

res = res.sort_values(["passes_all", "p_interaction_bh"],
                      ascending=[False, True])
res.to_csv(WS / "table_03_all_pair_cells.csv", index=False)

cand = res[res["passes_all"]].copy()
cand.to_csv(WS / "table_04_pair_candidates.csv", index=False)

print(f"[search] cells passing all criteria: {len(cand)}")
if len(cand):
    show = cand[["col_a", "val_a", "col_b", "val_b", "n", "churns",
                 "churn_rate", "ratio_to_baseline", "pred_additive",
                 "ratio_to_pred", "ci_low", "ci_high",
                 "p_interaction_bh", "p_vs_baseline_bh"]]
    with pd.option_context("display.max_rows", 100, "display.width", 260):
        print(show.to_string(index=False, float_format=lambda x: f"{x:.4f}"))

print("\n[search] top 15 by interaction p (all cells):")
top = res.sort_values("p_interaction_bh").head(15)
with pd.option_context("display.max_rows", 100, "display.width", 260):
    print(top[["col_a", "val_a", "col_b", "val_b", "n", "churn_rate",
               "pred_additive", "ci_low", "ci_high", "p_interaction_bh",
               "p_vs_baseline_bh", "passes_all"]]
          .to_string(index=False, float_format=lambda x: f"{x:.4f}"))
