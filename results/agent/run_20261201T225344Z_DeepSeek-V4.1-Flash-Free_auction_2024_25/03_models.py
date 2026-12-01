import pandas as pd
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.stats import spearmanr

from sklearn.linear_model import Ridge
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline

SEED = 42
np.random.seed(SEED)

SEASONS = ["2020_21", "2021_22", "2022_23", "2023_24", "2024_25"]
SIDX = {s: i for i, s in enumerate(SEASONS)}
QUOTA = {"P": 3, "D": 8, "C": 8, "A": 6}
ROLES = ["P", "D", "C", "A"]

hist = pd.read_csv("data/history.csv")
auc = pd.read_csv("data/auction.csv")
hist["sidx"] = hist["season"].map(SIDX)
auc["sidx"] = auc["season"].map(SIDX)

# ---------- lag lookup from history outcomes ----------
outcome = {}
for r in hist.itertuples(index=False):
    outcome[(r.player_key, r.sidx)] = dict(fp=r.fp_total, fm=r.fm if pd.notna(r.fm) else 0.0,
                                            pv=r.pv, role=r.role)

def build_features(df):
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

    # multi-season lags at offsets 2,3,4
    keys = df["player_key"].values
    sids = df["sidx"].values
    lag_fp = {k: [] for k in (2, 3, 4)}
    lag_pv = {k: [] for k in (2, 3, 4)}
    lag_fm = {k: [] for k in (2, 3, 4)}
    for key, s in zip(keys, sids):
        for k in (2, 3, 4):
            rec = outcome.get((key, s - k))
            lag_fp[k].append(rec["fp"] if rec else np.nan)
            lag_pv[k].append(rec["pv"] if rec else np.nan)
            lag_fm[k].append(rec["fm"] if rec else np.nan)
    for k in (2, 3, 4):
        out[f"lag{k}_fp"] = lag_fp[k]
        out[f"lag{k}_pv"] = lag_pv[k]
        out[f"lag{k}_fm"] = lag_fm[k]
        out[f"has_lag{k}"] = (~pd.isna(lag_fp[k])).astype(int)

    # weighted prior fp / pv / fm, offsets 1..4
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

    # fill remaining NaN lags
    for c in [c for c in out.columns if c.startswith("lag")]:
        out[c] = out[c].fillna(0.0)
    return out

Xh = build_features(hist)
Xa = build_features(auc)

OUTFIELD = ["log_qt_i", "qt_i", "pv_prev", "fm_prev", "fp_prev", "gf_prev", "ass_prev",
            "pen_goals_prev", "pen_taken_prev", "openplay_rate_prev", "pen_share_prev",
            "gf_pg", "ass_pg", "tier_low", "tier_high",
            "lag2_fp", "lag2_pv", "lag3_fp", "lag3_pv", "wfp", "wpv", "wfm", "n_prior"]
GOAL = ["log_qt_i", "qt_i", "pv_prev", "fm_prev", "fp_prev", "gs_rate_prev", "gs_pg",
        "pen_saved_prev", "pen_saved_rate", "tier_low", "tier_high",
        "lag2_fp", "lag2_pv", "lag3_fp", "lag3_pv", "wfp", "wpv", "wfm", "n_prior"]
FEATURES = {r: (GOAL if r == "P" else OUTFIELD) for r in ROLES}

# ---------- squad solver ----------
def solve_squad(df, values, budget=500):
    vals = np.asarray(values, dtype=float)
    cost = df["qt_i"].to_numpy(dtype=float)
    n = len(df)
    A = []
    lb = []
    ub = []
    # total players
    A.append(np.ones(n)); lb.append(25); ub.append(25)
    for r, k in QUOTA.items():
        A.append((df["role"] == r).to_numpy(dtype=float)); lb.append(k); ub.append(k)
    A.append(cost); lb.append(0); ub.append(budget)
    A = np.vstack(A)
    cons = LinearConstraint(A, lb, ub)
    res = milp(c=-vals, constraints=cons, integrality=np.ones(n),
               bounds=Bounds(0, 1), options={"time_limit": 30, "presolve": True})
    if not res.success:
        return None, None
    sel = np.round(res.x).astype(int)
    return sel, vals @ sel

def evaluate(name, pred, df, actual):
    pred = np.asarray(pred, dtype=float)
    err = pred - actual
    rmse = np.sqrt(np.mean(err ** 2))
    mae = np.mean(np.abs(err))
    sp = spearmanr(pred, actual).statistic
    sel, _ = solve_squad(df, pred)
    if sel is None:
        squad_fp = np.nan
    else:
        squad_fp = float(actual[sel == 1].sum())
    # oracle
    osel, _ = solve_squad(df, actual)
    oracle = float(actual[osel == 1].sum()) if osel is not None else np.nan
    return dict(model=name, rmse=round(rmse, 2), mae=round(mae, 2), spearman=round(sp, 3),
                squad_fp=round(squad_fp, 1), oracle_fp=round(oracle, 1),
                gap=round(oracle - squad_fp, 1) if not np.isnan(squad_fp) else np.nan)

# ---------- model definitions ----------
def fit_predict_ridge(train_df, Xtr, ytr, val_df, Xva):
    preds = np.zeros(len(val_df))
    for r in ROLES:
        trm = (train_df["role"] == r).to_numpy()
        vam = (val_df["role"] == r).to_numpy()
        if vam.sum() == 0:
            continue
        feats = FEATURES[r]
        model = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
        model.fit(Xtr.loc[trm, feats], ytr[trm])
        preds[vam] = model.predict(Xva.loc[vam, feats])
    return np.clip(preds, 0, None)

def fit_predict_ridge_log(train_df, Xtr, ytr, val_df, Xva):
    preds = np.zeros(len(val_df))
    for r in ROLES:
        trm = (train_df["role"] == r).to_numpy()
        vam = (val_df["role"] == r).to_numpy()
        if vam.sum() == 0:
            continue
        feats = FEATURES[r]
        model = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
        model.fit(Xtr.loc[trm, feats], np.log1p(ytr[trm]))
        preds[vam] = np.expm1(model.predict(Xva.loc[vam, feats]))
    return np.clip(preds, 0, None)

def fit_predict_hgb(train_df, Xtr, ytr, val_df, Xva):
    preds = np.zeros(len(val_df))
    for r in ROLES:
        trm = (train_df["role"] == r).to_numpy()
        vam = (val_df["role"] == r).to_numpy()
        if vam.sum() == 0:
            continue
        feats = FEATURES[r]
        model = HistGradientBoostingRegressor(
            max_iter=300, max_depth=2, min_samples_leaf=15, learning_rate=0.05,
            l2_regularization=1.0, random_state=SEED)
        model.fit(Xtr.loc[trm, feats], ytr[trm])
        preds[vam] = model.predict(Xva.loc[vam, feats])
    return np.clip(preds, 0, None)

def fit_predict_rf(train_df, Xtr, ytr, val_df, Xva):
    preds = np.zeros(len(val_df))
    for r in ROLES:
        trm = (train_df["role"] == r).to_numpy()
        vam = (val_df["role"] == r).to_numpy()
        if vam.sum() == 0:
            continue
        feats = FEATURES[r]
        model = RandomForestRegressor(n_estimators=400, max_depth=4, min_samples_leaf=8,
                                      max_features=0.5, random_state=SEED, n_jobs=-1)
        model.fit(Xtr.loc[trm, feats], ytr[trm])
        preds[vam] = model.predict(Xva.loc[vam, feats])
    return np.clip(preds, 0, None)

def fit_predict_gbr(train_df, Xtr, ytr, val_df, Xva):
    preds = np.zeros(len(val_df))
    for r in ROLES:
        trm = (train_df["role"] == r).to_numpy()
        vam = (val_df["role"] == r).to_numpy()
        if vam.sum() == 0:
            continue
        feats = FEATURES[r]
        model = GradientBoostingRegressor(n_estimators=250, max_depth=2, min_samples_leaf=12,
                                          learning_rate=0.03, subsample=0.8, random_state=SEED)
        model.fit(Xtr.loc[trm, feats], ytr[trm])
        preds[vam] = model.predict(Xva.loc[vam, feats])
    return np.clip(preds, 0, None)

MODELS = {
    "naive_fp_prev": lambda tr, Xtr, ytr, va, Xva: np.clip(Xva["fp_prev"].to_numpy(), 0, None),
    "ridge": fit_predict_ridge,
    "ridge_log": fit_predict_ridge_log,
    "hgb": fit_predict_hgb,
    "rf": fit_predict_rf,
    "gbr": fit_predict_gbr,
}

# ---------- expanding-window validation ----------
print("=== EXPANDING-WINDOW VALIDATION (train on all seasons before validation season) ===")
all_rows = []
for vname in ["2021_22", "2022_23", "2023_24"]:
    vs = SIDX[vname]
    tr_mask = hist["sidx"] < vs
    va_mask = hist["sidx"] == vs
    tr_df = hist[tr_mask].reset_index(drop=True)
    va_df = hist[va_mask].reset_index(drop=True)
    Xtr = Xh[tr_mask].reset_index(drop=True)
    Xva = Xh[va_mask].reset_index(drop=True)
    ytr = tr_df["fp_total"].to_numpy()
    actual = va_df["fp_total"].to_numpy()
    print(f"\n-- validate {vname} (train n={len(tr_df)}, val n={len(va_df)}) --")
    for name, fn in MODELS.items():
        pred = fn(tr_df, Xtr, ytr, va_df, Xva)
        res = evaluate(name, pred, va_df, actual)
        res["season"] = vname
        all_rows.append(res)
        print(f"  {name:14s} RMSE {res['rmse']:6.2f} MAE {res['mae']:6.2f} "
              f"Spearman {res['spearman']: .3f} squad {res['squad_fp']:7.1f} "
              f"(oracle {res['oracle_fp']:7.1f}, gap {res['gap']:6.1f})")

res_df = pd.DataFrame(all_rows)
res_df.to_csv("workspace/cv_expanding.csv", index=False)

print("\n=== AVERAGE ACROSS VALIDATION SEASONS ===")
agg = res_df.groupby("model").agg(
    mean_rmse=("rmse", "mean"), mean_mae=("mae", "mean"),
    mean_spearman=("spearman", "mean"), mean_squad=("squad_fp", "mean"),
    mean_gap=("gap", "mean")).sort_values("mean_gap")
print(agg.round(3).to_string())
agg.to_csv("workspace/cv_expanding_avg.csv")
