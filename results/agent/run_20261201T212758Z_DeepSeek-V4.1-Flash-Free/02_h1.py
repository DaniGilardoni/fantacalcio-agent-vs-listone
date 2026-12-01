"""02 - H1: out-of-sample comparison (A vs B), by season, and in-sample B_season."""

import json
import numpy as np
import pandas as pd
from scipy import stats

from util import (
    load_data, build_design, fit_ols, cluster_cov, oos_metrics,
    ROLES, SEASONS, PRIOR_COLS,
)

RNG_SEED = 42
N_BOOT = 2000
MAIN_TEST = "2025_26"

df = load_data()
y = df["fp_total"].to_numpy(float)


def fit_score(train_mask, test_mask, include_season=False):
    """Fit A and B on train, score on test. Returns dict."""
    tr = df[train_mask]
    te = df[test_mask]
    ytr = tr["fp_total"].to_numpy(float)
    yte = te["fp_total"].to_numpy(float)

    Xa_tr, names_a = build_design(tr, include_prior=False, include_season=include_season)
    Xb_tr, names_b = build_design(tr, include_prior=True, include_season=include_season)
    Xa_te, _ = build_design(te, include_prior=False, include_season=include_season)
    Xb_te, _ = build_design(te, include_prior=True, include_season=include_season)
    assert set(names_a).issubset(set(names_b))

    ba, _, _ = fit_ols(Xa_tr, ytr)
    bb, _, _ = fit_ols(Xb_tr, ytr)
    pa = Xa_te @ ba
    pb = Xb_te @ bb

    r2a, rmsea = oos_metrics(yte, pa)
    r2b, rmseb = oos_metrics(yte, pb)
    return {
        "r2_a": r2a, "r2_b": r2b, "r2_gain": r2b - r2a,
        "rmse_a": rmsea, "rmse_b": rmseb,
        "nte": int(test_mask.sum()),
        "_ytest": yte, "_pa": pa, "_pb": pb,
    }


# ---- H1 out of sample, every season (A and B have no season fixed effects) ----
by_season = []
main_pack = None
for s in SEASONS:
    train = (df["season"] != s).to_numpy()
    test = (df["season"] == s).to_numpy()
    res = fit_score(train, test, include_season=False)
    by_season.append({
        "test_season": s,
        "r2_a": res["r2_a"], "r2_b": res["r2_b"], "r2_gain": res["r2_gain"],
        "rmse_a": res["rmse_a"], "rmse_b": res["rmse_b"],
    })
    if s == MAIN_TEST:
        main_pack = res

# print row accounting (no rows dropped)
print(f"rows total={len(df)}; per-season test sizes=" +
      str(df.groupby('season').size().sort_index().to_dict()))

# ---- bootstrap for the main-season gain: resample test rows, models fixed ----
rng = np.random.default_rng(RNG_SEED)
ytest = main_pack["_ytest"]
pa = main_pack["_pa"]
pb = main_pack["_pb"]
n = len(ytest)
gains = np.empty(N_BOOT)
for b in range(N_BOOT):
    idx = rng.integers(0, n, n)
    yb = ytest[idx]
    sst = np.sum((yb - yb.mean()) ** 2)
    sse_a = np.sum((yb - pa[idx]) ** 2)
    sse_b = np.sum((yb - pb[idx]) ** 2)
    gains[b] = (1.0 - sse_b / sst) - (1.0 - sse_a / sst)
gain_ci_low = float(np.percentile(gains, 2.5))
gain_ci_high = float(np.percentile(gains, 97.5))

h1_main = {
    "test_season": MAIN_TEST,
    "r2_a": main_pack["r2_a"], "r2_b": main_pack["r2_b"],
    "r2_gain": main_pack["r2_gain"],
    "rmse_a": main_pack["rmse_a"], "rmse_b": main_pack["rmse_b"],
    "gain_ci_low": gain_ci_low, "gain_ci_high": gain_ci_high,
}

# ---- H1 in sample: B_season, clustered SE by player_key ----
Xb, names_b = build_design(df, include_season=True, ref_season=SEASONS[0])
beta, fitted, resid = fit_ols(Xb, y)
V, G = cluster_cov(Xb, resid, df["player_key"].to_numpy(), beta_k=Xb.shape[1])
se = np.sqrt(np.diag(V))
dfree = G - 1

coef_rows = []
for col in PRIOR_COLS:
    j = names_b.index(col)
    role, term = col.split(":", 1)
    tstat = beta[j] / se[j]
    p = 2.0 * stats.t.sf(abs(tstat), dfree)
    coef_rows.append({
        "role": role, "term": term,
        "estimate": float(beta[j]), "se": float(se[j]), "p_value": float(p),
    })

# joint Wald over the 16 prior-term coefficients (chi-square, 16 df)
idxs = [names_b.index(c) for c in PRIOR_COLS]
b_sub = beta[idxs]
V_sub = V[np.ix_(idxs, idxs)]
W = float(b_sub @ np.linalg.solve(V_sub, b_sub))
joint_p = float(stats.chi2.sf(W, len(idxs)))

h1_in_sample = {"joint_wald_p": joint_p, "coefficients": coef_rows}

print(f"h1_main {json.dumps(h1_main)}")
print(f"in-sample clusters G={G}, prior terms={len(idxs)}, wald W={W:.3f} p={joint_p:.3e}")

with open("workspace/h1_main.json", "w") as f:
    json.dump(h1_main, f, indent=2)
pd.DataFrame(by_season).to_csv("workspace/h1_by_season.csv", index=False)
pd.DataFrame(coef_rows).to_csv("workspace/h1_in_sample.csv", index=False)
with open("workspace/h1_in_sample_meta.json", "w") as f:
    json.dump({"joint_wald_p": joint_p, "wald_chi2": W, "wald_df": len(idxs),
               "clusters": G, "seed": RNG_SEED, "n_boot": N_BOOT,
               "gain_ci_low": gain_ci_low, "gain_ci_high": gain_ci_high}, f, indent=2)
