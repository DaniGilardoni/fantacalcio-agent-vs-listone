"""H1/H2 analysis of Fantacalcio initial prices.

Run from the agent folder: python3 workspace/01_run_analysis.py
Reads data/clean.csv, writes tables and results.json into workspace/.
No rows are dropped; filtering is applied by the model designs only.
"""

import json
import os
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

BASE = "/private/tmp/opencode_sandbox/agent"
DATA = os.path.join(BASE, "data", "clean.csv")
OUT = os.path.join(BASE, "workspace")

ROLES = ["P", "D", "C", "A"]
# role-specific prior terms: term -> roles in which it is defined
PRIOR_ROLES = {
    "fm_prev": ["P", "D", "C", "A"],
    "pv_prev": ["P", "D", "C", "A"],
    "openplay_rate_prev": ["D", "C", "A"],
    "pen_share_prev": ["D", "C", "A"],
    "gs_rate_prev": ["P"],
    "pen_saved_prev": ["P"],
}
ROLE_FILL_COLS = [
    "openplay_rate_prev",
    "pen_share_prev",
    "gs_rate_prev",
    "pen_saved_prev",
]

# ---------------------------------------------------------------------------
# load and prepare
# ---------------------------------------------------------------------------
df = pd.read_csv(DATA)
print(f"[rows] loaded: {len(df)} rows, {df['player_key'].nunique()} distinct players")
assert len(df) == 2164, len(df)

for c in ROLE_FILL_COLS:
    n_missing = int(df[c].isna().sum())
    df[c] = df[c].fillna(0.0)
    print(f"[fill] {c}: {n_missing} empty cells set to 0 (rows kept: {len(df)})")

SEASONS = sorted(df["season"].unique())
assert "2025_26" in SEASONS
TEST_SEASON = "2025_26"

BASE_COLS = (
    ["const"]
    + [f"role_{r}" for r in ROLES[1:]]  # P is the reference role
    + [f"log_qt_i:{r}" for r in ROLES]
)
PRIOR_COLS = [f"{t}:{r}" for t, roles in PRIOR_ROLES.items() for r in roles]
SEASON_COLS = [f"season_{s}" for s in SEASONS[1:]]  # 2020_21 is the reference

A_COLS = BASE_COLS
B_COLS = BASE_COLS + PRIOR_COLS
A_SEASON_COLS = BASE_COLS + SEASON_COLS
B_SEASON_COLS = BASE_COLS + PRIOR_COLS + SEASON_COLS


def build_design(frame):
    """Full design: role dummies, role-specific log_qt_i slopes, role-specific
    prior-term slopes (only for defined roles), additive season dummies."""
    X = pd.DataFrame(index=frame.index)
    X["const"] = 1.0
    for r in ROLES[1:]:
        X[f"role_{r}"] = (frame["role"] == r).astype(float)
    for r in ROLES:
        X[f"log_qt_i:{r}"] = np.where(frame["role"] == r, frame["log_qt_i"], 0.0)
    for term, roles in PRIOR_ROLES.items():
        for r in roles:
            X[f"{term}:{r}"] = np.where(frame["role"] == r, frame[term], 0.0)
    for s in SEASONS[1:]:
        X[f"season_{s}"] = (frame["season"] == s).astype(float)
    return X


DESIGN = build_design(df)
assert list(DESIGN.columns) == BASE_COLS + PRIOR_COLS + SEASON_COLS
print(f"[design] {DESIGN.shape[1]} columns; A={len(A_COLS)}, B={len(B_COLS)}, "
      f"A_season={len(A_SEASON_COLS)}, B_season={len(B_SEASON_COLS)}")


def fit_ols(frame, cols, cluster=False):
    X = DESIGN.loc[frame.index, cols]
    y = frame["fp_total"].to_numpy(dtype=float)
    model = sm.OLS(y, X.to_numpy(dtype=float), hasconst=True)
    if cluster:
        return model.fit(
            cov_type="cluster",
            cov_kwds={"groups": frame["player_key"].to_numpy()},
        )
    return model.fit()


def predict(res, frame, cols):
    X = DESIGN.loc[frame.index, cols]
    return X.to_numpy(dtype=float) @ res.params


def oos_metrics(y, pred_a, pred_b):
    sse_a = float(np.sum((y - pred_a) ** 2))
    sse_b = float(np.sum((y - pred_b) ** 2))
    sst = float(np.sum((y - np.mean(y)) ** 2))
    r2_a = 1.0 - sse_a / sst
    r2_b = 1.0 - sse_b / sst
    n = len(y)
    return {
        "r2_a": r2_a,
        "r2_b": r2_b,
        "r2_gain": r2_b - r2_a,
        "rmse_a": float(np.sqrt(sse_a / n)),
        "rmse_b": float(np.sqrt(sse_b / n)),
        "n_test": int(n),
    }


# ---------------------------------------------------------------------------
# H1 main: fit A and B on 2020_21..2024_25, test 2025_26
# ---------------------------------------------------------------------------
train = df[df["season"] != TEST_SEASON]
test = df[df["season"] == TEST_SEASON]
print(f"[H1 main] train rows={len(train)}, test rows={len(test)}")

res_a_main = fit_ols(train, A_COLS)
res_b_main = fit_ols(train, B_COLS)
y_test = test["fp_total"].to_numpy(dtype=float)
pred_a = predict(res_a_main, test, A_COLS)
pred_b = predict(res_b_main, test, B_COLS)
main = oos_metrics(y_test, pred_a, pred_b)

# 2000 bootstrap resamples of the test rows, models fixed, seed 42.
rng = np.random.default_rng(42)
n_test = len(test)
gains = np.empty(2000, dtype=float)
for b in range(2000):
    idx = rng.integers(0, n_test, n_test)
    yb = y_test[idx]
    pa = pred_a[idx]
    pb = pred_b[idx]
    sse_a = np.sum((yb - pa) ** 2)
    sse_b = np.sum((yb - pb) ** 2)
    sst = np.sum((yb - np.mean(yb)) ** 2)  # SST around each resample mean
    gains[b] = (sse_a - sse_b) / sst  # = (1 - sse_b/sst) - (1 - sse_a/sst)
ci_low, ci_high = np.percentile(gains, [2.5, 97.5])
main["test_season"] = TEST_SEASON
main["gain_ci_low"] = float(ci_low)
main["gain_ci_high"] = float(ci_high)
print(f"[H1 main] R2 A={main['r2_a']:.4f} B={main['r2_b']:.4f} "
      f"gain={main['r2_gain']:.4f} CI=[{ci_low:.4f},{ci_high:.4f}]")

# ---------------------------------------------------------------------------
# H1 every season: fit A and B on the other five, test one
# ---------------------------------------------------------------------------
by_season = []
for s in SEASONS:
    tr = df[df["season"] != s]
    te = df[df["season"] == s]
    ra = fit_ols(tr, A_COLS)
    rb = fit_ols(tr, B_COLS)
    yt = te["fp_total"].to_numpy(dtype=float)
    m = oos_metrics(yt, predict(ra, te, A_COLS), predict(rb, te, B_COLS))
    m["test_season"] = s
    by_season.append(m)
    print(f"[H1 season] {s}: n_train={len(tr)} n_test={len(te)} "
          f"gain={m['r2_gain']:.4f}")

# ---------------------------------------------------------------------------
# H1 in sample: B_season on all rows, clustered by player_key
# ---------------------------------------------------------------------------
res_bs = fit_ols(df, B_SEASON_COLS, cluster=True)
n_clusters = int(df["player_key"].nunique())
df_cluster = n_clusters - 1  # cluster-robust t reference df
print(f"[H1 in sample] rows={len(df)}, params={len(res_bs.params)}, "
      f"clusters={n_clusters}, t df={df_cluster}")

coef_rows = []
for term, roles in PRIOR_ROLES.items():
    for r in roles:
        name = f"{term}:{r}"
        j = B_SEASON_COLS.index(name)
        est = float(res_bs.params[j])
        se = float(res_bs.bse[j])
        p = float(2.0 * stats.t.sf(abs(est / se), df_cluster))
        coef_rows.append(
            {
                "role": r,
                "term": term,
                "estimate": est,
                "se": se,
                "p_value": p,
            }
        )

prior_idx = [B_SEASON_COLS.index(name) for term, roles in PRIOR_ROLES.items() for r in roles for name in [f"{term}:{r}"]]
bvec = res_bs.params[prior_idx]
V = res_bs.cov_params()[np.ix_(prior_idx, prior_idx)]
wald_q = float(bvec @ np.linalg.inv(V) @ bvec)
wald_df = len(prior_idx)
wald_p = float(stats.chi2.sf(wald_q, wald_df))  # chi-square Wald
print(f"[H1 in sample] Wald chi2({wald_df})={wald_q:.3f} p={wald_p:.3e}")

# ---------------------------------------------------------------------------
# H2: A_season on all rows, residuals, role x price_tier cells
# ---------------------------------------------------------------------------
res_as = fit_ols(df, A_SEASON_COLS)
df = df.copy()
df["resid_as"] = df["fp_total"].to_numpy(dtype=float) - predict(res_as, df, A_SEASON_COLS)
print(f"[H2] A_season R2={res_as.rsquared:.4f}, residuals mean={df['resid_as'].mean():.3e}")

TIERS = ["low", "mid", "high"]
cells = []
for r in ROLES:
    for t in TIERS:
        sub = df[(df["role"] == r) & (df["price_tier"] == t)]
        n = len(sub)
        if n == 0:
            cells.append(dict(role=r, price_tier=t, n=0, mean_residual=np.nan,
                              ci_low=np.nan, ci_high=np.nan, p_value=np.nan,
                              points_per_credit=np.nan))
            continue
        Xc = np.ones((n, 1))
        fit_c = sm.OLS(sub["resid_as"].to_numpy(dtype=float), Xc, hasconst=True).fit(
            cov_type="cluster", cov_kwds={"groups": sub["player_key"].to_numpy()}
        )
        g = int(sub["player_key"].nunique())
        dfree = g - 1
        mean_c = float(fit_c.params[0])
        se_c = float(fit_c.bse[0])
        crit = float(stats.t.ppf(0.975, dfree))
        p_c = float(2.0 * stats.t.sf(abs(mean_c / se_c), dfree))
        ppc = float(sub["fp_total"].sum() / sub["qt_i"].sum()) if sub["qt_i"].sum() > 0 else np.nan
        cells.append(
            {
                "role": r,
                "price_tier": t,
                "n": int(n),
                "mean_residual": mean_c,
                "ci_low": mean_c - crit * se_c,
                "ci_high": mean_c + crit * se_c,
                "p_value": p_c,
                "points_per_credit": ppc,
            }
        )


def bh_qvalues(pvals):
    p = np.asarray(pvals, dtype=float)
    n = len(p)
    order = np.argsort(p)
    ranked = p[order] * n / np.arange(1, n + 1)
    ranked = np.minimum.accumulate(ranked[::-1])[::-1]
    q = np.empty(n)
    q[order] = np.clip(ranked, 0.0, 1.0)
    return q


pvals = np.array([c["p_value"] for c in cells], dtype=float)
qs = bh_qvalues(pvals)
for c, q in zip(cells, qs):
    c["q_value"] = float(q)
    c["significant"] = bool(q < 0.05)

# H2 by season: same residuals, no refit
by_season_cells = []
for s in SEASONS:
    for r in ROLES:
        for t in TIERS:
            sub = df[(df["season"] == s) & (df["role"] == r) & (df["price_tier"] == t)]
            by_season_cells.append(
                {
                    "season": s,
                    "role": r,
                    "price_tier": t,
                    "n": int(len(sub)),
                    "mean_residual": float(sub["resid_as"].mean()) if len(sub) else np.nan,
                }
            )
print(f"[H2] cells={len(cells)}, by-season cells={len(by_season_cells)}")

# ---------------------------------------------------------------------------
# write tables
# ---------------------------------------------------------------------------
pd.DataFrame([main]).to_csv(os.path.join(OUT, "h1_main.csv"), index=False)
pd.DataFrame(by_season).to_csv(os.path.join(OUT, "h1_by_season.csv"), index=False)
pd.DataFrame(coef_rows).to_csv(os.path.join(OUT, "h1_in_sample.csv"), index=False)
pd.DataFrame(cells).to_csv(os.path.join(OUT, "h2_cells.csv"), index=False)
pd.DataFrame(by_season_cells).to_csv(
    os.path.join(OUT, "h2_cells_by_season.csv"), index=False
)
pd.DataFrame(
    [{"wald_chi2": wald_q, "wald_df": wald_df, "wald_p": wald_p,
      "n_rows": len(df), "n_players": int(df["player_key"].nunique()),
      "n_train_main": int(len(train)), "n_test_main": int(len(test))}]
).to_csv(os.path.join(OUT, "h1_wald_and_counts.csv"), index=False)

results = {
    "n_rows": int(len(df)),
    "n_players": int(df["player_key"].nunique()),
    "seasons": SEASONS,
    "h1_main": main,
    "h1_by_season": by_season,
    "h1_in_sample": {
        "joint_wald_p": wald_p,
        "wald_chi2": wald_q,
        "wald_df": wald_df,
        "coefficients": coef_rows,
    },
    "h2_cells": cells,
    "h2_cells_by_season": by_season_cells,
}
with open(os.path.join(OUT, "results.json"), "w") as f:
    json.dump(results, f, indent=2)
print("[done] wrote tables and results.json")
