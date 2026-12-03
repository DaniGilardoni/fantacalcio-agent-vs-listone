import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import RidgeCV, HuberRegressor, ElasticNetCV
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler, OneHotEncoder, SplineTransformer
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error

RNG = 42
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 80)

hist = pd.read_csv("data/history.csv")
auc = pd.read_csv("data/auction.csv")

BASE_NUM = ["qt_i", "log_qt_i", "pv_prev", "fm_prev", "gf_prev",
            "pen_goals_prev", "pen_taken_prev", "ass_prev", "gs_prev",
            "pen_saved_prev", "openplay_rate_prev", "pen_share_prev", "gs_rate_prev"]


def add_features(df):
    d = df.copy()
    pv = d["pv_prev"].replace(0, np.nan)
    d["gf_pg"] = d["gf_prev"] / pv
    d["ass_pg"] = d["ass_prev"] / pv
    d["pen_goals_pg"] = d["pen_goals_prev"] / pv
    d["gs_pg"] = d["gs_prev"] / pv
    d["pen_conv"] = np.where(d["pen_taken_prev"] > 0,
                             d["pen_goals_prev"] / d["pen_taken_prev"], 0.0)
    d["openplay_rate_prev"] = d["openplay_rate_prev"].fillna(0.0)
    d["pen_share_prev"] = d["pen_share_prev"].fillna(0.0)
    d["pen_saved_prev"] = d["pen_saved_prev"].fillna(0.0)
    d["gs_rate_prev"] = d["gs_rate_prev"].fillna(0.0)
    d["prev_fp"] = d["fm_prev"] * d["pv_prev"]
    d["prev_fp_sqrt"] = np.sqrt(d["prev_fp"])
    return d


hist_f = add_features(hist)
auc_f = add_features(auc)
NUM = BASE_NUM + ["gf_pg", "ass_pg", "pen_goals_pg", "gs_pg", "pen_conv", "prev_fp", "prev_fp_sqrt"]
CAT = ["role", "price_tier"]
SEASONS = sorted(hist_f["season"].unique())


def design_matrices(tr, te, feats_num, feats_cat, role_inter=False, price_inter=False):
    parts_tr, parts_te = [], []
    names = []
    # numeric raw
    parts_tr.append(tr[feats_num].to_numpy(float)); parts_te.append(te[feats_num].to_numpy(float))
    names += feats_num
    # categorical one-hot
    ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(tr[feats_cat])
    parts_tr.append(ohe.transform(tr[feats_cat])); parts_te.append(ohe.transform(te[feats_cat]))
    names += list(ohe.get_feature_names_out(feats_cat))
    if role_inter:
        for r in ["A", "C", "D", "P"]:
            ind = (tr["role"] == r).to_numpy(float)
            parts_tr.append(tr[feats_num].to_numpy(float) * ind[:, None])
            ind_te = (te["role"] == r).to_numpy(float)
            parts_te.append(te[feats_num].to_numpy(float) * ind_te[:, None])
            names += [f"{r}__{c}" for c in feats_num]
    if price_inter:
        for t in ["low", "mid", "high"]:
            ind = (tr["price_tier"] == t).to_numpy(float)
            parts_tr.append(tr[feats_num].to_numpy(float) * ind[:, None])
            ind_te = (te["price_tier"] == t).to_numpy(float)
            parts_te.append(te[feats_num].to_numpy(float) * ind_te[:, None])
            names += [f"{t}__{c}" for c in feats_num]
    Xtr = np.hstack(parts_tr); Xte = np.hstack(parts_te)
    # impute + scale
    imp = SimpleImputer(strategy="median").fit(Xtr)
    sc = StandardScaler().fit(imp.transform(Xtr))
    return sc.transform(imp.transform(Xtr)), sc.transform(imp.transform(Xte))


def metrics(y, p):
    return mean_absolute_error(y, p), mean_squared_error(y, p) ** 0.5, spearmanr(y, p).statistic


def loso(make_xy, model_name, clip=True):
    preds, ys, seasons = [], [], []
    for held in SEASONS:
        tr = hist_f[hist_f["season"] != held]
        te = hist_f[hist_f["season"] == held]
        Xtr, Xte, ytr, yte = make_xy(tr, te)
        if model_name == "ridge":
            m = RidgeCV(alphas=[0.1, 1, 3, 10, 30, 100, 300, 1000])
        elif model_name == "huber":
            m = make_pipeline(StandardScaler(), HuberRegressor(alpha=1e-3, epsilon=1.35, max_iter=1000))
        elif model_name == "enet":
            m = ElasticNetCV(l1_ratio=[0.2, 0.5, 0.8, 1.0], alphas=np.logspace(-3, 2, 30),
                             cv=5, random_state=RNG, max_iter=5000)
        elif model_name == "rf":
            m = RandomForestRegressor(n_estimators=600, min_samples_leaf=5, max_features=0.6,
                                      random_state=RNG, n_jobs=-1)
        else:
            raise ValueError(model_name)
        m.fit(Xtr, ytr)
        p = m.predict(Xte)
        if clip:
            p = np.clip(p, 0, 330)
        preds.append(p); ys.append(yte); seasons += [held] * len(p)
    y = np.concatenate(ys); p = np.concatenate(preds)
    mae, rmse, sp = metrics(y, p)
    return dict(model=model_name, mae=mae, rmse=rmse, spearman=sp), pd.DataFrame(
        {"season": seasons, "y": y, "pred": p, "role": hist_f["role"].to_numpy()})


configs = []
for fs_name, num_extra, role_i, price_i in [
    ("base", [], False, False),
    ("+prev_fp", ["prev_fp", "prev_fp_sqrt"], False, False),
    ("+prev_fp+roleX", ["prev_fp", "prev_fp_sqrt"], True, False),
    ("+prev_fp+roleX+priceX", ["prev_fp", "prev_fp_sqrt"], True, True),
]:
    feats_num = BASE_NUM + ["gf_pg", "ass_pg", "pen_goals_pg", "gs_pg", "pen_conv"] + num_extra
    for mdl in ["ridge", "huber", "enet", "rf"]:
        def make_xy(tr, te, fn=feats_num, ri=role_i, pi=price_i):
            return (*design_matrices(tr, te, fn, CAT, ri, pi),
                    tr["fp_total"].to_numpy(float), te["fp_total"].to_numpy(float))
        configs.append((fs_name, mdl, make_xy))

rows, allpred = [], []
for fs_name, mdl, make_xy in configs:
    r, pdf = loso(make_xy, mdl)
    r.update(features=fs_name, target="fp_total")
    rows.append(r)
    pdf["config"] = f"{fs_name}|{mdl}|fp"
    allpred.append(pdf)

# two-part models: pv and fm separately, product
for fs_name, num_extra, role_i, price_i in [
    ("base", [], False, False),
    ("+prev_fp", ["prev_fp", "prev_fp_sqrt"], False, False),
    ("+prev_fp+roleX", ["prev_fp", "prev_fp_sqrt"], True, False),
]:
    feats_num = BASE_NUM + ["gf_pg", "ass_pg", "pen_goals_pg", "gs_pg", "pen_conv"] + num_extra
    preds, ys, seasons, roles = [], [], [], []
    for held in SEASONS:
        tr = hist_f[hist_f["season"] != held]
        te = hist_f[hist_f["season"] == held]
        Xtr, Xte = design_matrices(tr, te, feats_num, CAT, role_i, price_i)
        m_pv = RidgeCV(alphas=[0.1, 1, 3, 10, 30, 100, 300, 1000]).fit(Xtr, tr["pv"])
        m_fm = RidgeCV(alphas=[0.1, 1, 3, 10, 30, 100, 300, 1000]).fit(
            Xtr[tr["fm"].notna()], tr.loc[tr["fm"].notna(), "fm"])
        p = np.clip(m_pv.predict(Xte), 0, 38) * np.clip(m_fm.predict(Xte), 3, 10)
        p = np.clip(p, 0, 330)
        preds.append(p); ys.append(te["fp_total"].to_numpy()); seasons += [held] * len(p)
    y = np.concatenate(ys); p = np.concatenate(preds)
    mae, rmse, sp = metrics(y, p)
    rows.append(dict(model="twopart_ridge", features=fs_name, target="pv*fm",
                     mae=mae, rmse=rmse, spearman=sp))
    allpred.append(pd.DataFrame({"season": seasons, "y": y, "pred": p,
                                 "role": hist_f["role"].to_numpy(),
                                 "config": f"{fs_name}|twopart_ridge|pvfm"}))

res = pd.DataFrame(rows).sort_values("mae")
print("=== LOSO model comparison (target fp_total unless stated) ===")
print(res.round(3).to_string(index=False))

best = res.iloc[0]
print("\nBest config:", best["features"], best["model"], best["target"], "MAE", round(best["mae"], 2))

# save all predictions for role diagnostics of best config
ap = pd.concat(allpred, ignore_index=True)
ap.to_csv("workspace/cv_all_predictions.csv", index=False)
res.to_csv("workspace/model_cv_experiments.csv", index=False)

# diagnostics on best config
bestcfg = f"{best['features']}|{best['model']}|fp" if best["target"] == "fp_total" else f"{best['features']}|{best['model']}|pvfm"
b = ap[ap["config"] == bestcfg].copy()
b["err"] = b["pred"] - b["y"]
print("\n=== best config diagnostics by role ===")
print(b.groupby("role").agg(n=("y", "size"), mae=("err", lambda e: e.abs().mean()),
                            bias=("err", "mean"), spearman=("y", lambda s: 0)).round(2))
for role, g in b.groupby("role"):
    print(role, "spearman", round(spearmanr(g["y"], g["pred"]).statistic, 3))
print("\n=== best config error by predicted-decile (all roles) ===")
b["bin"] = pd.qcut(b["pred"], 10, duplicates="drop")
print(b.groupby("bin", observed=True).agg(n=("y", "size"), pred_mean=("pred", "mean"),
      actual_mean=("y", "mean"), bias=("err", "mean"), mae=("err", lambda e: e.abs().mean())).round(1))
print("\nwrote workspace/model_cv_experiments.csv, workspace/cv_all_predictions.csv")
