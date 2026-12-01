"""04_more.py - extra features, robust loss, and ensembles vs the ridge baseline."""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from scipy.optimize import milp, LinearConstraint, Bounds
from sklearn.linear_model import Ridge, HuberRegressor, LogisticRegression
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler

SEED = 42
np.random.seed(SEED)
H = pd.read_csv("../data/history.csv")

def featurize(df):
    d = df.copy()
    d["fp_prev"] = d.fm_prev * d.pv_prev
    d["gf_rate"] = d.gf_prev / d.pv_prev.clip(lower=1)
    d["ass_rate"] = d.ass_prev / d.pv_prev.clip(lower=1)
    d["pen_goals_rate"] = d.pen_goals_prev / d.pv_prev.clip(lower=1)
    for r in "PDCA":
        d["r_" + r] = (d.role == r).astype(int)
    return d

BASE = ["log_qt_i", "pv_prev", "fm_prev", "fp_prev", "gf_rate", "ass_rate",
        "pen_goals_rate", "openplay_rate_prev", "pen_share_prev",
        "gs_prev", "gs_rate_prev", "pen_saved_prev"]
ROLES = ["r_P", "r_D", "r_C", "r_A"]
EXTRA = ["qt_pct", "tier_low", "tier_mid", "tier_high"]

def add_extra(d):
    d["qt_pct"] = d.groupby("role").qt_i.rank(pct=True)
    d["tier_low"] = (d.price_tier == "low").astype(int)
    d["tier_mid"] = (d.price_tier == "mid").astype(int)
    d["tier_high"] = (d.price_tier == "high").astype(int)
    return d

def prep(train, test, extra=False):
    dtr = add_extra(featurize(train)) if extra else featurize(train)
    dte = add_extra(featurize(test)) if extra else featurize(test)
    cols = BASE + ROLES + (EXTRA if extra else [])
    Xtr = dtr[cols].astype(float).values; Xte = dte[cols].astype(float).values
    imp = SimpleImputer(strategy="median").fit(Xtr)
    sc = StandardScaler().fit(imp.transform(Xtr))
    return sc.transform(imp.transform(Xtr)), sc.transform(imp.transform(Xte)), dtr, dte

def ridge(train, test, alpha=5.0, extra=False):
    A, B, dtr, dte = prep(train, test, extra)
    return Ridge(alpha=alpha).fit(A, dtr.fp_total.values).predict(B)

def huber(train, test, alpha=1.0, eps=1.35, extra=False):
    A, B, dtr, dte = prep(train, test, extra)
    return HuberRegressor(alpha=alpha, epsilon=eps, max_iter=2000).fit(A, dtr.fp_total.values).predict(B)

def rf(train, test, leaf=5, extra=False):
    A, B, dtr, dte = prep(train, test, extra)
    m = RandomForestRegressor(n_estimators=800, min_samples_leaf=leaf, max_features=0.5,
                              random_state=SEED, n_jobs=-1).fit(A, dtr.fp_total.values)
    return m.predict(B)

def twopart(train, test, alpha=3.0, extra=False):
    A, B, dtr, dte = prep(train, test, extra)
    pos = dtr.pv.values > 0
    ppos = LogisticRegression(C=0.3, max_iter=2000).fit(A, pos.astype(int)).predict_proba(B)[:, 1]
    pv = np.clip(Ridge(alpha=alpha).fit(A[pos], dtr.pv.values[pos]).predict(B), 1, 38)
    fm = np.clip(Ridge(alpha=alpha).fit(A[pos], dtr.fm.values[pos]).predict(B), 1, 12)
    return ppos * pv * fm

def squad_fp(pred, d, budget=500, quotas={"P": 3, "D": 8, "C": 8, "A": 6}):
    n = len(d); cost = d.qt_i.values.astype(float)
    cons = [LinearConstraint(cost.reshape(1, -1), -np.inf, budget)]
    for r, q in quotas.items():
        cons.append(LinearConstraint((d.role.values == r).astype(float).reshape(1, -1), q, q))
    res = milp(c=-np.asarray(pred, float), constraints=cons, integrality=np.ones(n), bounds=Bounds(0, 1))
    if not res.success:
        return None
    return d.fp_total.values[res.x > 0.5].sum()

FOLDS = [(["2020_21"], "2021_22"), (["2020_21", "2021_22"], "2022_23")]

def evaluate(fn, label):
    out = []
    for tr_s, te_s in FOLDS:
        tr = H[H.season.isin(tr_s)]; te = H[H.season == te_s].reset_index(drop=True)
        p = np.clip(fn(tr, te), 0, None)
        out.append(dict(model=label, fold=te_s,
                        MAE=round(np.mean(np.abs(te.fp_total.values - p)), 2),
                        spearman=round(spearmanr(te.fp_total.values, p).correlation, 3),
                        squad_fp=round(squad_fp(p, te), 1),
                        oracle_fp=round(squad_fp(te.fp_total.values, te), 1)))
    return out

rows = []
rows += evaluate(lambda tr, te: ridge(tr, te, 5), "ridge_a5")
rows += evaluate(lambda tr, te: ridge(tr, te, 5, extra=True), "ridge_extra")
rows += evaluate(lambda tr, te: huber(tr, te, 1.0), "huber_a1")
rows += evaluate(lambda tr, te: huber(tr, te, 0.1), "huber_a0.1")
rows += evaluate(lambda tr, te: rf(tr, te, 5), "rf_leaf5")
rows += evaluate(lambda tr, te: rf(tr, te, 10), "rf_leaf10")
rows += evaluate(lambda tr, te: twopart(tr, te), "twopart")
# ensembles (simple mean of z-scored preds to preserve scale then rescale to mean level)
def ens(train, test):
    parts = [ridge(train, test, 5), twopart(train, test), rf(train, test, 10)]
    return np.mean(parts, axis=0)
rows += evaluate(ens, "ens_ridge_tp_rf")
def ens2(train, test):
    return 0.5 * ridge(train, test, 5) + 0.5 * twopart(train, test)
rows += evaluate(ens2, "ens_ridge_tp")

res = pd.DataFrame(rows)
res["ratio"] = (res.squad_fp / res.oracle_fp).round(3)
pd.set_option("display.width", 220)
print(res.to_string(index=False))
print("\nMean:\n", res.groupby("model")[["MAE", "spearman", "ratio"]].mean().round(3).sort_values("MAE"))
res.to_csv("04_more_results.csv", index=False)
