"""02_validate.py - forward-chaining comparison of candidate models (no raw rows)."""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor, GradientBoostingRegressor
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression

SEED = 42
np.random.seed(SEED)

H = pd.read_csv("../data/history.csv")

def featurize(df):
    d = df.copy()
    d["fp_prev"] = d.fm_prev * d.pv_prev
    d["gf_rate"] = d.gf_prev / d.pv_prev.clip(lower=1)
    d["ass_rate"] = d.ass_prev / d.pv_prev.clip(lower=1)
    d["pen_goals_rate"] = d.pen_goals_prev / d.pv_prev.clip(lower=1)
    d["keeper"] = (d.role == "P").astype(int)
    d["defender"] = (d.role == "D").astype(int)
    d["mid"] = (d.role == "C").astype(int)
    d["fwd"] = (d.role == "A").astype(int)
    return d

FEATS = ["log_qt_i", "pv_prev", "fm_prev", "fp_prev", "gf_rate", "ass_rate",
         "pen_goals_rate", "openplay_rate_prev", "pen_share_prev",
         "gs_prev", "gs_rate_prev", "pen_saved_prev",
         "keeper", "defender", "mid", "fwd"]

def get_xy(df):
    d = featurize(df)
    return d[FEATS].values.astype(float), d["fp_total"].values.astype(float), d

def metrics(y, p):
    y = np.asarray(y); p = np.asarray(p)
    return dict(MAE=np.mean(np.abs(y - p)),
                RMSE=np.sqrt(np.mean((y - p) ** 2)),
                spearman=spearmanr(y, p).correlation)

def metrics_by_role(y, p, roles):
    out = {}
    for r in ["P", "D", "C", "A"]:
        m = roles == r
        if m.sum() > 2:
            out[r] = round(spearmanr(y[m], p[m]).correlation, 3)
    return out

# ---------- model builders ----------
def m_mean(train, test):
    d = featurize(train)
    prior = d.groupby("role").fp_total.mean()
    return featurize(test).role.map(prior).fillna(d.fp_total.mean()).values

def ridge_pipe(alpha):
    return make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=alpha))

def m_ridge(train, test, alpha=3.0):
    Xtr, ytr, _ = get_xy(train); Xte, _, _ = get_xy(test)
    mdl = ridge_pipe(alpha).fit(Xtr, ytr)
    return mdl.predict(Xte)

def m_ridge_log(train, test, alpha=3.0):
    Xtr, ytr, _ = get_xy(train); Xte, _, _ = get_xy(test)
    mdl = ridge_pipe(alpha).fit(Xtr, np.log1p(ytr))
    return np.expm1(mdl.predict(Xte))

def m_rf(train, test, **kw):
    Xtr, ytr, _ = get_xy(train); Xte, _, _ = get_xy(test)
    mdl = make_pipeline(SimpleImputer(strategy="median"),
                        RandomForestRegressor(n_estimators=500, min_samples_leaf=5,
                                              max_features=0.6, random_state=SEED, n_jobs=-1)).fit(Xtr, ytr)
    return mdl.predict(Xte)

def m_hgb(train, test, **kw):
    Xtr, ytr, _ = get_xy(train); Xte, _, _ = get_xy(test)
    mdl = HistGradientBoostingRegressor(max_iter=300, learning_rate=0.05,
                                        max_leaf_nodes=15, min_samples_leaf=15,
                                        l2_regularization=1.0, random_state=SEED).fit(Xtr, ytr)
    return mdl.predict(Xte)

def m_gbr_log(train, test, **kw):
    Xtr, ytr, _ = get_xy(train); Xte, _, _ = get_xy(test)
    mdl = make_pipeline(SimpleImputer(strategy="median"),
                        GradientBoostingRegressor(n_estimators=300, learning_rate=0.04,
                                                  max_depth=2, subsample=0.8,
                                                  random_state=SEED)).fit(Xtr, np.log1p(ytr))
    return np.expm1(mdl.predict(Xte))

def m_twopart(train, test, alpha=3.0):
    """P(pv>0) * E[pv|pv>0] * E[fm|pv>0], each ridge/logistic."""
    dtr = featurize(train); dte = featurize(test)
    Xtr = dtr[FEATS].values.astype(float); Xte = dte[FEATS].values.astype(float)
    imp = SimpleImputer(strategy="median").fit(Xtr)
    Xtr, Xte = imp.transform(Xtr), imp.transform(Xte)
    sc = StandardScaler().fit(Xtr); Xtr, Xte = sc.transform(Xtr), sc.transform(Xte)
    pos = dtr.pv.values > 0
    clf = LogisticRegression(C=0.3, max_iter=2000).fit(Xtr, pos.astype(int))
    ppos = clf.predict_proba(Xte)[:, 1]
    pv_mdl = Ridge(alpha=alpha).fit(Xtr[pos], dtr.pv.values[pos])
    fm_mdl = Ridge(alpha=alpha).fit(Xtr[pos], dtr.fm.values[pos])
    pv_hat = np.clip(pv_mdl.predict(Xte), 1, 38)
    fm_hat = np.clip(fm_mdl.predict(Xte), 1, 12)
    return ppos * pv_hat * fm_hat

MODELS = {
    "role_mean": m_mean,
    "ridge_a3": m_ridge,
    "ridge_log": m_ridge_log,
    "rf": m_rf,
    "hgb": m_hgb,
    "gbr_log": m_gbr_log,
    "twopart": m_twopart,
}

FOLDS = [
    (["2020_21"], "2021_22"),
    (["2020_21", "2021_22"], "2022_23"),
]

rows = []
for name, fn in MODELS.items():
    for train_seasons, test_season in FOLDS:
        tr = H[H.season.isin(train_seasons)]
        te = H[H.season == test_season]
        p = fn(tr, te)
        p = np.clip(p, 0, None)
        m = metrics(te.fp_total.values, p)
        rows.append(dict(model=name, fold=f"{'+'.join(train_seasons)}->{test_season}",
                         MAE=round(m["MAE"], 2), RMSE=round(m["RMSE"], 2),
                         spearman=round(m["spearman"], 3),
                         by_role=metrics_by_role(te.fp_total.values, p, te.role.values)))

res = pd.DataFrame(rows)
pd.set_option("display.width", 200)
print(res.to_string(index=False))
print("\nMean over folds (MAE / spearman):")
print(res.groupby("model")[["MAE", "RMSE", "spearman"]].mean().round(3).sort_values("MAE"))
res.to_csv("02_validate_results.csv", index=False)
