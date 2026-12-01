import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge, LinearRegression
from sklearn.ensemble import (
    RandomForestRegressor,
    GradientBoostingRegressor,
    HistGradientBoostingRegressor,
    ExtraTreesRegressor,
)
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import mean_absolute_error, mean_squared_error
from scipy.stats import spearmanr

RS = 42
hist = pd.read_csv("data/history.csv")
auc = pd.read_csv("data/auction.csv")


def build_features(df):
    d = df.copy()
    for c in ["gs_prev", "pen_saved_prev", "gs_rate_prev", "openplay_rate_prev", "pen_share_prev"]:
        d[c] = d[c].fillna(0.0)
    d["prev_fp_proxy"] = d["fm_prev"] * d["pv_prev"]
    d["att_return_prev"] = (d["gf_prev"] - d["pen_goals_prev"] + d["ass_prev"])
    d["is_gk"] = (d["role"] == "P").astype(int)
    return d


hist = build_features(hist)
auc = build_features(auc)

num_cols = [
    "log_qt_i", "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev",
    "pen_taken_prev", "ass_prev", "gs_prev", "pen_saved_prev",
    "openplay_rate_prev", "pen_share_prev", "gs_rate_prev",
    "prev_fp_proxy", "att_return_prev",
]
cat_cols = ["role", "price_tier"]
all_cols = num_cols + cat_cols


def make_models():
    pre = ColumnTransformer(
        [("num", StandardScaler(), num_cols),
         ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), cat_cols)]
    )
    models = {}
    models["linear"] = Pipeline([("pre", pre), ("m", LinearRegression())])
    models["ridge_10"] = Pipeline([("pre", pre), ("m", Ridge(alpha=10.0))])
    models["ridge_100"] = Pipeline([("pre", pre), ("m", Ridge(alpha=100.0))])
    models["gbr"] = Pipeline([("pre", pre), ("m", GradientBoostingRegressor(
        n_estimators=400, max_depth=3, learning_rate=0.03, subsample=0.8,
        loss="squared_error", random_state=RS))])
    models["gbr_huber"] = Pipeline([("pre", pre), ("m", GradientBoostingRegressor(
        n_estimators=500, max_depth=3, learning_rate=0.03, subsample=0.8,
        loss="huber", random_state=RS))])
    models["rf"] = Pipeline([("pre", pre), ("m", RandomForestRegressor(
        n_estimators=500, max_depth=8, min_samples_leaf=5, random_state=RS, n_jobs=-1))])
    models["et"] = Pipeline([("pre", pre), ("m", ExtraTreesRegressor(
        n_estimators=500, max_depth=10, min_samples_leaf=5, random_state=RS, n_jobs=-1))])
    return models


seasons = sorted(hist["season"].unique())
rows = []
pred_store = {}
for name, proto in make_models().items():
    preds = pd.Series(index=hist.index, dtype=float)
    for s in seasons:
        tr = hist[hist["season"] != s]
        te = hist[hist["season"] == s]
        mdl = make_models()[name]
        mdl.fit(tr[all_cols], tr["fp_total"])
        preds.loc[te.index] = mdl.predict(te[all_cols])
    pred_store[name] = preds
    for s in seasons:
        mask = hist["season"] == s
        y = hist.loc[mask, "fp_total"]
        p = preds[mask]
        rows.append({
            "model": name, "season": s,
            "mae": mean_absolute_error(y, p),
            "rmse": np.sqrt(mean_squared_error(y, p)),
            "spearman": spearmanr(y, p).correlation,
        })
    y = hist["fp_total"]
    rows.append({
        "model": name, "season": "ALL",
        "mae": mean_absolute_error(y, preds),
        "rmse": np.sqrt(mean_squared_error(y, preds)),
        "spearman": spearmanr(y, preds).correlation,
    })

res = pd.DataFrame(rows)
print("=== LOSO CV by model (all rows) ===")
print(res[res["season"] == "ALL"].to_string(index=False))
print("\n=== per-season RMSE ===")
print(res.pivot(index="model", columns="season", values="rmse").round(2).to_string())
print("\n=== per-season MAE ===")
print(res.pivot(index="model", columns="season", values="mae").round(2).to_string())

# simple baselines
print("\n=== baselines ===")
base = hist["fm_prev"] * hist["pv_prev"]
print("prev_season_fp_proxy: MAE %.2f RMSE %.2f Spearman %.3f" % (
    mean_absolute_error(hist["fp_total"], base),
    np.sqrt(mean_squared_error(hist["fp_total"], base)),
    spearmanr(hist["fp_total"], base).correlation))
res.to_csv("workspace/02_cv_results.csv", index=False)

# best model by role
print("\n=== best GBR by role ===")
for role in ["P", "D", "C", "A"]:
    mask = hist["role"] == role
    y = hist.loc[mask, "fp_total"]
    p = pred_store["gbr"][mask]
    print(role, "MAE %.2f RMSE %.2f Spearman %.3f" % (
        mean_absolute_error(y, p), np.sqrt(mean_squared_error(y, p)),
        spearmanr(y, p).correlation))
