import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error
from scipy.stats import spearmanr

RS = 42
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 60)

hist = pd.read_csv("data/history.csv")
auc = pd.read_csv("data/auction.csv")


def add_prev(df):
    d = df.copy()
    for c in ["gs_prev", "pen_saved_prev", "gs_rate_prev", "openplay_rate_prev", "pen_share_prev"]:
        d[c] = d[c].fillna(0.0)
    d["prev_fp_proxy"] = d["fm_prev"] * d["pv_prev"]
    d["att_return_prev"] = d["gf_prev"] - d["pen_goals_prev"] + d["ass_prev"]
    return d


hist = add_prev(hist)
auc = add_prev(auc)


def add_cohort_pct(df):
    d = df.copy()
    d["qt_pct_role_season"] = d.groupby(["season", "role"])["qt_i"].rank(pct=True)
    return d


hist = add_cohort_pct(hist)
auc = add_cohort_pct(auc)


def career_for_history(hist):
    cols = ["career_n", "career_fp_mean", "career_fp_last", "career_fm_mean",
            "career_pv_mean", "career_fp_best"]
    out = pd.DataFrame(index=hist.index, columns=cols, dtype=float)
    for pk, sub in hist.groupby("player_key"):
        i = sub.sort_values("season")
        fp = i["fp_total"].to_numpy(float)
        pv = i["pv"].to_numpy(float)
        fm = i["fm"].fillna(0.0).to_numpy(float)
        n = len(i)
        idx = i.index
        prior = np.arange(n, dtype=float)
        cs_fp = np.cumsum(fp)
        cs_fmpv = np.cumsum(fm * pv)
        cs_pv = np.cumsum(pv)
        with np.errstate(invalid="ignore", divide="ignore"):
            mean_fp = np.where(prior > 0, (cs_fp - fp) / prior, np.nan)
            mean_pv = np.where(prior > 0, (cs_pv - pv) / prior, np.nan)
            mean_fm = np.where((cs_pv - pv) > 0, (cs_fmpv - fm * pv) / (cs_pv - pv), np.nan)
        last_fp = np.concatenate([[np.nan], fp[:-1]])
        best = np.full(n, np.nan)
        run = -np.inf
        for j in range(n):
            best[j] = run if j > 0 else np.nan
            run = max(run, fp[j]) if j > 0 else fp[j]
        out.loc[idx, "career_n"] = prior
        out.loc[idx, "career_fp_mean"] = mean_fp
        out.loc[idx, "career_fp_last"] = last_fp
        out.loc[idx, "career_fm_mean"] = mean_fm
        out.loc[idx, "career_pv_mean"] = mean_pv
        out.loc[idx, "career_fp_best"] = best
    return out


def career_for_auction(auc, hist):
    cols = ["career_n", "career_fp_mean", "career_fp_last", "career_fm_mean",
            "career_pv_mean", "career_fp_best"]
    out = pd.DataFrame(index=auc.index, columns=cols, dtype=float)
    for pk, sub in hist.groupby("player_key"):
        fp = sub["fp_total"].to_numpy(float)
        pv = sub["pv"].to_numpy(float)
        fm = sub["fm"].fillna(0.0).to_numpy(float)
        n = len(sub)
        m = auc["player_key"] == pk
        if not m.any():
            continue
        out.loc[m, "career_n"] = n
        out.loc[m, "career_fp_mean"] = fp.mean()
        out.loc[m, "career_pv_mean"] = pv.mean()
        out.loc[m, "career_fm_mean"] = (fm * pv).sum() / pv.sum() if pv.sum() > 0 else np.nan
        out.loc[m, "career_fp_last"] = fp[-1]
        out.loc[m, "career_fp_best"] = fp.max()
    return out


ch = career_for_history(hist)
ca = career_for_auction(auc, hist)
hist = pd.concat([hist, ch], axis=1)
auc = pd.concat([auc, ca], axis=1)

base_num = [
    "log_qt_i", "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev",
    "pen_taken_prev", "ass_prev", "gs_prev", "pen_saved_prev",
    "openplay_rate_prev", "pen_share_prev", "gs_rate_prev",
    "prev_fp_proxy", "att_return_prev",
]
career_num = ["career_n", "career_fp_mean", "career_fp_last", "career_fm_mean",
              "career_pv_mean", "career_fp_best"]
cat_cols = ["role", "price_tier"]

feature_sets = {
    "prev": base_num,
    "prev_career": base_num + career_num,
    "prev_career_pct": base_num + career_num + ["qt_pct_role_season"],
    "prev_pct": base_num + ["qt_pct_role_season"],
}


def make_model(kind, num_cols):
    pre = ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
        ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), cat_cols),
    ])
    if kind == "linear":
        m = LinearRegression()
    elif kind == "ridge10":
        m = Ridge(alpha=10.0)
    elif kind == "gbr":
        m = GradientBoostingRegressor(n_estimators=400, max_depth=3, learning_rate=0.03,
                                      subsample=0.8, random_state=RS)
    elif kind == "rf":
        m = RandomForestRegressor(n_estimators=500, max_depth=8, min_samples_leaf=5,
                                  random_state=RS, n_jobs=-1)
    return Pipeline([("pre", pre), ("m", m)])


seasons = sorted(hist["season"].unique())
forward_seasons = seasons[1:]  # 2021_22 .. 2024_25
rows = []
for fs_name, num_cols in feature_sets.items():
    all_cols = num_cols + cat_cols
    for kind in ["linear", "ridge10", "gbr", "rf"]:
        preds = pd.Series(index=hist.index, dtype=float)
        for s in forward_seasons:
            tr = hist[hist["season"] < s]
            te = hist[hist["season"] == s]
            mdl = make_model(kind, num_cols)
            mdl.fit(tr[all_cols], tr["fp_total"])
            preds.loc[te.index] = mdl.predict(te[all_cols])
        mask = hist["season"].isin(forward_seasons)
        y = hist.loc[mask, "fp_total"]
        p = preds[mask]
        rows.append({
            "features": fs_name, "model": kind,
            "mae": mean_absolute_error(y, p),
            "rmse": np.sqrt(mean_squared_error(y, p)),
            "spearman": spearmanr(y, p).correlation,
        })
res = pd.DataFrame(rows).sort_values("rmse")
print("=== forward-chaining CV (train all prior seasons) ===")
print(res.to_string(index=False))
res.to_csv("workspace/03_cv_results.csv", index=False)
