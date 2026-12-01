"""03 - H2: residuals from A_season, role x price_tier cells and by-season cells."""

import json
import numpy as np
import pandas as pd
from scipy import stats

from util import load_data, build_design, fit_ols, ROLES, TIERS, SEASONS

df = load_data()
y = df["fp_total"].to_numpy(float)

# Fit A_season on all rows (spec). Residuals used for every H2 table.
Xa, names_a = build_design(df, include_prior=False, include_season=True, ref_season=SEASONS[0])
beta, fitted, resid = fit_ols(Xa, y)
df = df.copy()
df["resid"] = resid
print(f"A_season fit on {len(df)} rows, {Xa.shape[1]} columns; no rows dropped")

# cluster-robust mean of a residual vector (regression on a constant)
def cell_mean_cluster(r, groups):
    r = np.asarray(r, float)
    n = len(r)
    m = r.mean()
    e = r - m
    g = np.asarray(groups)
    order = np.argsort(g, kind="stable")
    gs = g[order]
    es = e[order]
    idx = np.flatnonzero(np.r_[True, gs[1:] != gs[:-1], True])
    meat = 0.0
    for a, b in zip(idx[:-1], idx[1:]):
        s = es[a:b].sum()
        meat += s * s
    G = len(idx) - 1
    c = (G / (G - 1.0)) if G > 1 else np.nan  # K=1 -> (N-1)/(N-K)=1
    var = meat / (n * n) * c
    se = np.sqrt(var)
    if G > 1:
        tcrit = stats.t.ppf(0.975, G - 1)
        p = 2.0 * stats.t.sf(abs(m / se), G - 1)
    else:
        tcrit, p = np.nan, np.nan
    return m, se, m - tcrit * se, m + tcrit * se, p, G


def bh_qvalues(pvals):
    p = np.asarray(pvals, float)
    m = len(p)
    order = np.argsort(p)
    ranked = p[order]
    q = ranked * m / np.arange(1, m + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]
    out = np.empty(m)
    out[order] = np.clip(q, 0, 1)
    return out


# ---- H2: 12 role x price_tier cells, pooled over seasons ----
rows = []
for role in ROLES:
    for tier in TIERS:
        c = df[(df["role"] == role) & (df["price_tier"] == tier)]
        m, se, lo, hi, p, G = cell_mean_cluster(c["resid"].to_numpy(), c["player_key"].to_numpy())
        ppc = float(c["fp_total"].sum() / c["qt_i"].sum())
        rows.append({
            "role": role, "price_tier": tier, "n": int(len(c)),
            "mean_residual": float(m), "ci_low": float(lo), "ci_high": float(hi),
            "p_value": float(p), "q_value": np.nan, "significant": False,
            "_se": float(se), "_clusters": int(G), "_ppc": ppc,
        })
h2 = pd.DataFrame(rows)
h2["q_value"] = bh_qvalues(h2["p_value"].to_numpy())
h2["significant"] = h2["q_value"] < 0.05
h2["points_per_credit"] = h2["_ppc"]

h2_out = h2[["role", "price_tier", "n", "mean_residual", "ci_low", "ci_high",
             "p_value", "q_value", "significant", "points_per_credit"]]
h2_out.to_csv("workspace/h2_cells.csv", index=False)
h2[["role", "price_tier", "n", "mean_residual", "_se", "_clusters", "points_per_credit"]].to_csv(
    "workspace/h2_cells_diagnostics.csv", index=False)

print(h2_out.to_string(index=False))

# ---- H2 by season: same residuals, no refit ----
by = []
for s in SEASONS:
    d = df[df["season"] == s]
    for role in ROLES:
        for tier in TIERS:
            c = d[(d["role"] == role) & (d["price_tier"] == tier)]
            by.append({
                "season": s, "role": role, "price_tier": tier,
                "n": int(len(c)), "mean_residual": float(c["resid"].mean()),
            })
by_season = pd.DataFrame(by)
by_season.to_csv("workspace/h2_by_season.csv", index=False)
print(f"h2_cells_by_season entries={len(by_season)}, min_n={int(by_season['n'].min())}")
