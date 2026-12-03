import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import (HistGradientBoostingRegressor, RandomForestRegressor,
                              ExtraTreesRegressor, GradientBoostingRegressor)
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error

RNG = 42
pd.set_option("display.width", 180)
pd.set_option("display.max_columns", 60)

hist = pd.read_csv("data/history.csv")
auc = pd.read_csv("data/auction.csv")

BASE_NUM = ["qt_i", "log_qt_i", "pv_prev", "fm_prev", "gf_prev",
            "pen_goals_prev", "pen_taken_prev", "ass_prev", "gs_prev",
            "pen_saved_prev", "openplay_rate_prev", "pen_share_prev", "gs_rate_prev"]
CAT = ["role", "price_tier"]
STATE = ["player_key", "season"]


def add_features(df):
    d = df.copy()
    pv = d["pv_prev"].replace(0, np.nan)
    d["gf_pg"] = d["gf_prev"] / pv
    d["ass_pg"] = d["ass_prev"] / pv
    d["pen_goals_pg"] = d["pen_goals_prev"] / pv
    d["gs_pg"] = d["gs_prev"] / pv
    d["pen_conv"] = np.where(d["pen_taken_prev"] > 0,
                             d["pen_goals_prev"] / d["pen_taken_prev"], 0.0)
    # missing open-play / pen fields means goalkeeper; GK has no these fields
    d["openplay_rate_prev"] = d["openplay_rate_prev"].fillna(0.0)
    d["pen_share_prev"] = d["pen_share_prev"].fillna(0.0)
    # missing GK-only fields means outfield; set 0
    d["pen_saved_prev"] = d["pen_saved_prev"].fillna(0.0)
    d["gs_rate_prev"] = d["gs_rate_prev"].fillna(0.0)
    return d


EXTRA = ["gf_pg", "ass_pg", "pen_goals_pg", "gs_pg", "pen_conv"]
NUM = BASE_NUM + EXTRA
FEATS = NUM + CAT

hist_f = add_features(hist)
auc_f = add_features(auc)


def make_model(kind):
    if kind == "ridge":
        pre = ColumnTransformer([
            ("num", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), NUM),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CAT),
        ])
        return make_pipeline(pre, Ridge(alpha=10.0))
    if kind == "rf":
        pre = ColumnTransformer([
            ("num", SimpleImputer(strategy="median"), NUM),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT),
        ])
        return make_pipeline(pre, RandomForestRegressor(
            n_estimators=500, min_samples_leaf=4, max_features=0.7,
            random_state=RNG, n_jobs=-1))
    if kind == "et":
        pre = ColumnTransformer([
            ("num", SimpleImputer(strategy="median"), NUM),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT),
        ])
        return make_pipeline(pre, ExtraTreesRegressor(
            n_estimators=500, min_samples_leaf=4, max_features=0.7,
            random_state=RNG, n_jobs=-1))
    if kind == "gbr":
        pre = ColumnTransformer([
            ("num", SimpleImputer(strategy="median"), NUM),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CAT),
        ])
        return make_pipeline(pre, GradientBoostingRegressor(
            n_estimators=300, learning_rate=0.03, max_depth=2,
            subsample=0.8, random_state=RNG))
    if kind == "hgb":
        pre = ColumnTransformer([
            ("num", SimpleImputer(strategy="median"), NUM),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CAT),
        ])
        return make_pipeline(pre, HistGradientBoostingRegressor(
            max_iter=400, learning_rate=0.05, max_leaf_nodes=15,
            min_samples_leaf=10, l2_regularization=1.0, random_state=RNG))
    raise ValueError(kind)


def eval_pred(y, p):
    return dict(mae=mean_absolute_error(y, p),
                rmse=mean_squared_error(y, p) ** 0.5,
                spearman=spearmanr(y, p).statistic)


SEASONS = sorted(hist_f["season"].unique())
rows = []
for kind in ["ridge", "rf", "et", "gbr", "hgb"]:
    for held in SEASONS:
        tr = hist_f[hist_f["season"] != held]
        te = hist_f[hist_f["season"] == held]
        m = make_model(kind)
        m.fit(tr[FEATS], tr["fp_total"])
        p = m.predict(te[FEATS])
        r = eval_pred(te["fp_total"].to_numpy(), p)
        r.update(model=kind, held_out=held, n_train=len(tr), n_test=len(te))
        rows.append(r)
        # per role
        for role, g in te.groupby("role"):
            pp = m.predict(g[FEATS])
            rr = eval_pred(g["fp_total"].to_numpy(), pp)
            rr.update(model=kind, held_out=held, role=role, n_train=len(tr), n_test=len(g))
            rows.append(rr)

res = pd.DataFrame(rows)
# overall only (role NaN)
overall = res[res["role"].isna()] if "role" in res else res
print("=== LOSO overall (all seasons, all rows) ===")
print(overall.groupby("model")[["mae", "rmse", "spearman"]].mean().round(3).sort_values("mae"))
print("\n=== LOSO by held-out season, MAE ===")
print(overall.pivot(index="held_out", columns="model", values="mae").round(1))
print("\n=== LOSO by held-out season, spearman ===")
print(overall.pivot(index="held_out", columns="model", values="spearman").round(3))

byrole = res[res["role"].notna()]
print("\n=== LOSO mean by role ===")
print(byrole.groupby(["model", "role"])[["mae", "spearman"]].mean().round(3))

# baseline carry-forward (previous season fp = fm_prev * pv_prev) evaluated on same held-out seasons
bl = []
for held in SEASONS:
    te = hist_f[hist_f["season"] == held]
    p = te["fm_prev"] * te["pv_prev"]
    r = eval_pred(te["fp_total"].to_numpy(), p.to_numpy())
    r.update(model="carry_forward", held_out=held)
    bl.append(r)
    for role, g in te.groupby("role"):
        pp = g["fm_prev"] * g["pv_prev"]
        rr = eval_pred(g["fp_total"].to_numpy(), pp.to_numpy())
        rr.update(model="carry_forward", held_out=held, role=role)
        bl.append(rr)
bl = pd.DataFrame(bl)
print("\n=== carry-forward baseline (all, mean over seasons) ===")
print(bl[bl["role"].isna()][["mae", "rmse", "spearman"]].mean().round(3))
print("\n=== carry-forward by role ===")
print(bl[bl["role"].notna()].groupby("role")[["mae", "spearman"]].mean().round(3))

res.to_csv("workspace/model_cv_results.csv", index=False)
bl.to_csv("workspace/model_cv_baseline.csv", index=False)
print("\nwrote workspace/model_cv_results.csv, workspace/model_cv_baseline.csv")
