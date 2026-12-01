"""Shared library for the Fantacalcio valuation task.

All features for a target season row use only information from strictly earlier
seasons (row's own *_prev columns describe season s-1; lags 2-4 come from
history outcomes), so there is no leakage.
"""
import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge, HuberRegressor, Lasso
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

SEED = 42
SEASONS = ["2020_21", "2021_22", "2022_23", "2023_24", "2024_25"]
SIDX = {s: i for i, s in enumerate(SEASONS)}
QUOTA = {"P": 3, "D": 8, "C": 8, "A": 6}
ROLES = ["P", "D", "C", "A"]
BUDGET = 500


def load_data():
    hist = pd.read_csv("data/history.csv")
    auc = pd.read_csv("data/auction.csv")
    hist["sidx"] = hist["season"].map(SIDX)
    auc["sidx"] = auc["season"].map(SIDX)
    return hist, auc


def make_outcome(hist):
    out = {}
    for r in hist.itertuples(index=False):
        out[(r.player_key, r.sidx)] = dict(
            fp=r.fp_total, fm=(r.fm if pd.notna(r.fm) else 0.0), pv=r.pv, role=r.role)
    return out


def build_features(df, outcome, use_lags=True):
    out = pd.DataFrame(index=df.index)
    out["log_qt_i"] = df["log_qt_i"].values
    out["qt_i"] = df["qt_i"].values
    out["pv_prev"] = df["pv_prev"].values
    out["fm_prev"] = df["fm_prev"].values
    out["fp_prev"] = (df["fm_prev"] * df["pv_prev"]).values
    out["gf_prev"] = df["gf_prev"].values
    out["ass_prev"] = df["ass_prev"].values
    out["pen_goals_prev"] = df["pen_goals_prev"].values
    out["pen_taken_prev"] = df["pen_taken_prev"].values
    out["openplay_rate_prev"] = df["openplay_rate_prev"].fillna(0.0).values
    out["pen_share_prev"] = df["pen_share_prev"].fillna(0.0).values
    out["gs_rate_prev"] = df["gs_rate_prev"].fillna(0.0).values
    out["pen_saved_prev"] = df["pen_saved_prev"].fillna(0.0).values
    out["gf_pg"] = (df["gf_prev"] / df["pv_prev"]).values
    out["ass_pg"] = (df["ass_prev"] / df["pv_prev"]).values
    out["gs_pg"] = (df["gs_prev"] / df["pv_prev"]).values
    out["pen_saved_rate"] = (df["pen_saved_prev"].fillna(0.0) / df["pv_prev"]).values
    out["tier_low"] = (df["price_tier"] == "low").astype(int).values
    out["tier_high"] = (df["price_tier"] == "high").astype(int).values
    for r in ROLES:
        out[f"role_{r}"] = (df["role"] == r).astype(int).values

    keys = df["player_key"].values
    sids = df["sidx"].values
    lag_fp = {k: [] for k in (2, 3, 4)}
    lag_pv = {k: [] for k in (2, 3, 4)}
    lag_fm = {k: [] for k in (2, 3, 4)}
    for key, s in zip(keys, sids):
        for k in (2, 3, 4):
            rec = outcome.get((key, s - k)) if use_lags else None
            lag_fp[k].append(rec["fp"] if rec else np.nan)
            lag_pv[k].append(rec["pv"] if rec else np.nan)
            lag_fm[k].append(rec["fm"] if rec else np.nan)
    for k in (2, 3, 4):
        out[f"lag{k}_fp"] = lag_fp[k]
        out[f"lag{k}_pv"] = lag_pv[k]
        out[f"lag{k}_fm"] = lag_fm[k]
        out[f"has_lag{k}"] = (~pd.isna(lag_fp[k])).astype(int)

    w = {1: 0.50, 2: 0.25, 3: 0.15, 4: 0.10}
    wfp, wpv, wfm, nprior = [], [], [], []
    for i in range(len(df)):
        vals_fp = {1: out["fp_prev"].iloc[i]}
        vals_pv = {1: out["pv_prev"].iloc[i]}
        vals_fm = {1: out["fm_prev"].iloc[i]}
        for k in (2, 3, 4):
            v = out[f"lag{k}_fp"].iloc[i]
            if pd.notna(v):
                vals_fp[k] = v
                vals_pv[k] = out[f"lag{k}_pv"].iloc[i]
                vals_fm[k] = out[f"lag{k}_fm"].iloc[i]
        num_fp = sum(w[k] * vals_fp[k] for k in vals_fp)
        den_fp = sum(w[k] for k in vals_fp)
        num_pv = sum(w[k] * vals_pv[k] for k in vals_pv)
        den_pv = sum(w[k] for k in vals_pv)
        num_fm = sum(w[k] * vals_fm[k] for k in vals_fm)
        den_fm = sum(w[k] for k in vals_fm)
        wfp.append(num_fp / den_fp)
        wpv.append(num_pv / den_pv)
        wfm.append(num_fm / den_fm)
        nprior.append(len(vals_fp))
    out["wfp"] = wfp
    out["wpv"] = wpv
    out["wfm"] = wfm
    out["n_prior"] = nprior

    for c in [c for c in out.columns if c.startswith("lag")]:
        out[c] = out[c].fillna(0.0)
    return out


FULL_OUTFIELD = ["log_qt_i", "qt_i", "pv_prev", "fm_prev", "fp_prev", "gf_prev", "ass_prev",
                 "pen_goals_prev", "pen_taken_prev", "openplay_rate_prev", "pen_share_prev",
                 "gf_pg", "ass_pg", "tier_low", "tier_high",
                 "lag2_fp", "lag2_pv", "lag3_fp", "lag3_pv", "wfp", "wpv", "wfm", "n_prior"]
FULL_GOAL = ["log_qt_i", "qt_i", "pv_prev", "fm_prev", "fp_prev", "gs_rate_prev", "gs_pg",
             "pen_saved_prev", "pen_saved_rate", "tier_low", "tier_high",
             "lag2_fp", "lag2_pv", "lag3_fp", "lag3_pv", "wfp", "wpv", "wfm", "n_prior"]

CORE_OUTFIELD = ["log_qt_i", "pv_prev", "fm_prev", "fp_prev", "gf_pg", "ass_pg",
                 "openplay_rate_prev", "pen_share_prev", "tier_low", "tier_high",
                 "wfp", "wpv", "n_prior"]
CORE_GOAL = ["log_qt_i", "pv_prev", "fm_prev", "fp_prev", "gs_rate_prev", "gs_pg",
             "pen_saved_rate", "tier_low", "tier_high", "wfp", "wpv", "n_prior"]

NOLAG_OUTFIELD = ["log_qt_i", "qt_i", "pv_prev", "fm_prev", "fp_prev", "gf_prev", "ass_prev",
                  "pen_goals_prev", "pen_taken_prev", "openplay_rate_prev", "pen_share_prev",
                  "gf_pg", "ass_pg", "tier_low", "tier_high"]
NOLAG_GOAL = ["log_qt_i", "qt_i", "pv_prev", "fm_prev", "fp_prev", "gs_rate_prev", "gs_pg",
              "pen_saved_prev", "pen_saved_rate", "tier_low", "tier_high"]

FEATURE_SETS = {
    "full": {"P": FULL_GOAL, "D": FULL_OUTFIELD, "C": FULL_OUTFIELD, "A": FULL_OUTFIELD},
    "core": {"P": CORE_GOAL, "D": CORE_OUTFIELD, "C": CORE_OUTFIELD, "A": CORE_OUTFIELD},
    "nolag": {"P": NOLAG_GOAL, "D": NOLAG_OUTFIELD, "C": NOLAG_OUTFIELD, "A": NOLAG_OUTFIELD},
}


def solve_squad(df, values, budget=BUDGET):
    vals = np.asarray(values, dtype=float)
    cost = df["qt_i"].to_numpy(dtype=float)
    n = len(df)
    A = [np.ones(n)]
    lb = [25]
    ub = [25]
    for r, k in QUOTA.items():
        A.append((df["role"] == r).to_numpy(dtype=float))
        lb.append(k)
        ub.append(k)
    A.append(cost)
    lb.append(0)
    ub.append(budget)
    cons = LinearConstraint(np.vstack(A), lb, ub)
    res = milp(c=-vals, constraints=cons, integrality=np.ones(n),
               bounds=Bounds(0, 1), options={"time_limit": 30, "presolve": True})
    if not res.success:
        return None, None
    sel = np.round(res.x).astype(int)
    return sel, float(vals @ sel)


def evaluate(pred, df, actual):
    pred = np.asarray(pred, dtype=float)
    err = pred - actual
    rmse = float(np.sqrt(np.mean(err ** 2)))
    mae = float(np.mean(np.abs(err)))
    sp = float(spearmanr(pred, actual).statistic)
    sel, _ = solve_squad(df, pred)
    squad_fp = float(actual[sel == 1].sum()) if sel is not None else np.nan
    osel, _ = solve_squad(df, actual)
    oracle = float(actual[osel == 1].sum()) if osel is not None else np.nan
    return dict(rmse=rmse, mae=mae, spearman=sp, squad_fp=squad_fp,
                oracle_fp=oracle, gap=oracle - squad_fp)


def per_role_fit_predict(train_df, Xtr, ytr, val_df, Xva, feats_by_role, model_fn):
    preds = np.zeros(len(val_df))
    for r in ROLES:
        trm = (train_df["role"] == r).to_numpy()
        vam = (val_df["role"] == r).to_numpy()
        if vam.sum() == 0 or trm.sum() == 0:
            continue
        feats = feats_by_role[r]
        model = model_fn()
        model.fit(Xtr.loc[trm, feats], ytr[trm])
        preds[vam] = model.predict(Xva.loc[vam, feats])
    return np.clip(preds, 0, None)


def ridge_fn(alpha=10.0):
    return lambda: make_pipeline(StandardScaler(), Ridge(alpha=alpha))


def huber_fn(alpha=1.0):
    return lambda: make_pipeline(StandardScaler(),
                                 HuberRegressor(alpha=alpha, epsilon=1.35, max_iter=500))


def hgb_fn():
    return lambda: HistGradientBoostingRegressor(
        max_iter=300, max_depth=2, min_samples_leaf=15, learning_rate=0.05,
        l2_regularization=1.0, random_state=SEED)


def rf_fn():
    return lambda: RandomForestRegressor(n_estimators=400, max_depth=4, min_samples_leaf=8,
                                         max_features=0.5, random_state=SEED, n_jobs=-1)
