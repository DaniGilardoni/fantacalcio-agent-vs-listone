"""Shared helpers for the H1/H2 analysis.

Everything is OLS built from an explicit, named design matrix so the model
terms are auditable. Cluster-robust covariance is computed by hand to make the
finite-sample convention explicit and consistent:

    V = c * (X'X)^-1 [ sum_g X_g' u_g u_g' X_g ] (X'X)^-1
    c = G/(G-1) * (N-1)/(N-K)

p-values / CIs use a t distribution with G-1 degrees of freedom, where G is the
number of distinct player_key clusters in the fitted sample.
"""

import numpy as np
import pandas as pd
from scipy import stats

ROLES = ["P", "D", "C", "A"]
TIERS = ["low", "mid", "high"]
SEASONS = ["2020_21", "2021_22", "2022_23", "2023_24", "2024_25", "2025_26"]

# prior term -> roles in which it is defined (README + task spec)
PRIOR_SPEC = [
    ("fm_prev", ["P", "D", "C", "A"]),
    ("pv_prev", ["P", "D", "C", "A"]),
    ("openplay_rate_prev", ["D", "C", "A"]),
    ("pen_share_prev", ["D", "C", "A"]),
    ("gs_rate_prev", ["P"]),
    ("pen_saved_prev", ["P"]),
]

PRIOR_COLS = [f"{r}:{t}" for t, roles in PRIOR_SPEC for r in roles]


def load_data(path="data/clean.csv"):
    df = pd.read_csv(path, dtype={"player_key": str})
    # Role-specific blanks -> 0 before fitting (task spec).
    for c in ["openplay_rate_prev", "pen_share_prev", "gs_rate_prev", "pen_saved_prev"]:
        df[c] = df[c].fillna(0.0)
    return df


def build_design(df, include_prior=True, include_season=False, ref_season=None):
    """Return (X, feature_names) with named columns.

    include_prior=False gives Model A (role + role x log price);
    include_prior=True adds the role-specific prior-performance terms (Model B).
    """
    cols = {}
    role_mat = {r: (df["role"] == r).to_numpy(float) for r in ROLES}

    for r in ROLES:
        cols[f"role_{r}"] = role_mat[r]
    for r in ROLES:
        cols[f"{r}:log_qt_i"] = role_mat[r] * df["log_qt_i"].to_numpy(float)
    if include_prior:
        for term, roles in PRIOR_SPEC:
            vals = df[term].to_numpy(float)
            for r in roles:
                cols[f"{r}:{term}"] = role_mat[r] * vals

    if include_season:
        seasons = sorted(df["season"].unique())
        ref = ref_season if ref_season is not None else seasons[0]
        for s in seasons:
            if s == ref:
                continue
            cols[f"season_{s}"] = (df["season"] == s).to_numpy(float)

    names = list(cols.keys())
    X = np.column_stack([cols[c] for c in names])
    return X, names


def fit_ols(X, y):
    beta, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
    fitted = X @ beta
    resid = y - fitted
    return beta, fitted, resid


def cluster_cov(X, resid, groups, beta_k):
    """CR1 cluster-robust covariance with t(G-1) convention."""
    XtX_inv = np.linalg.pinv(X.T @ X)
    g = pd.Series(groups).to_numpy()
    sdf = pd.DataFrame({"g": g, "u": resid})
    meat = np.zeros((X.shape[1], X.shape[1]))
    # per-cluster score sums
    order = np.argsort(g, kind="stable")
    gs = g[order]
    Xs = X[order]
    us = resid[order]
    # boundaries
    idx = np.flatnonzero(np.r_[True, gs[1:] != gs[:-1], True])
    for a, b in zip(idx[:-1], idx[1:]):
        s = Xs[a:b].T @ us[a:b]
        meat += np.outer(s, s)
    G = len(idx) - 1
    N, K = X.shape
    c = (G / (G - 1.0)) * ((N - 1.0) / (N - K)) if G > 1 else np.nan
    V = c * (XtX_inv @ meat @ XtX_inv)
    return V, G


def oos_metrics(y, pred):
    y = np.asarray(y, float)
    pred = np.asarray(pred, float)
    sse = float(np.sum((y - pred) ** 2))
    sst = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - sse / sst
    rmse = float(np.sqrt(np.mean((y - pred) ** 2)))
    return r2, rmse
