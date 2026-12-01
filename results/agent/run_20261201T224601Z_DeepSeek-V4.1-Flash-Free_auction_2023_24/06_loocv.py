"""06_loocv.py - leave-one-season-out check of the finalist models (3 folds)."""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from scipy.optimize import milp, LinearConstraint, Bounds
from sklearn.linear_model import Ridge, LogisticRegression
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
    d["qt_pct"] = d.groupby("role").qt_i.rank(pct=True)
    d["tier_low"] = (d.price_tier == "low").astype(int)
    d["tier_mid"] = (d.price_tier == "mid").astype(int)
    d["tier_high"] = (d.price_tier == "high").astype(int)
    return d

BASE = ["log_qt_i", "pv_prev", "fm_prev", "fp_prev", "gf_rate", "ass_rate",
        "pen_goals_rate", "openplay_rate_prev", "pen_share_prev",
        "gs_prev", "gs_rate_prev", "pen_saved_prev"]
ROLES = ["r_P", "r_D", "r_C", "r_A"]
EXTRA = ["qt_pct", "tier_low", "tier_mid", "tier_high"]

def build(train, test, inter=None):
    dtr, dte = featurize(train), featurize(test)
    cols = BASE + ROLES + EXTRA
    Xtr = dtr[cols].astype(float).values; Xte = dte[cols].astype(float).values
    if inter:
        A1 = dtr[inter].astype(float).values; B1 = dte[inter].astype(float).values
        Rtr = dtr[ROLES].astype(float).values; Rte = dte[ROLES].astype(float).values
        Xtr = np.hstack([Xtr] + [A1 * Rtr[:, [i]] for i in range(4)])
        Xte = np.hstack([Xte] + [B1 * Rte[:, [i]] for i in range(4)])
    imp = SimpleImputer(strategy="median").fit(Xtr)
    sc = StandardScaler().fit(imp.transform(Xtr))
    return sc.transform(imp.transform(Xtr)), sc.transform(imp.transform(Xte)), dtr, dte

def ridge(train, test, alpha=5.0, inter=None):
    A, B, dtr, dte = build(train, test, inter)
    return Ridge(alpha=alpha).fit(A, dtr.fp_total.values).predict(B)

def twopart(train, test, alpha=3.0):
    A, B, dtr, dte = build(train, test)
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
    return d.fp_total.values[res.x > 0.5].sum() if res.success else None

SEASONS = ["2020_21", "2021_22", "2022_23"]
MODELS = {
    "extra_a5": lambda tr, te: ridge(tr, te, 5),
    "extra_int_qt_a5": lambda tr, te: ridge(tr, te, 5, inter=["log_qt_i"]),
    "extra_int_fpprev_a5": lambda tr, te: ridge(tr, te, 5, inter=["fp_prev"]),
    "extra_int_qt_fpprev_a5": lambda tr, te: ridge(tr, te, 5, inter=["log_qt_i", "fp_prev"]),
    "twopart": lambda tr, te: twopart(tr, te),
}

rows = []
for name, fn in MODELS.items():
    for te_s in SEASONS:
        tr = H[H.season != te_s]; te = H[H.season == te_s].reset_index(drop=True)
        p = np.clip(fn(tr, te), 0, None)
        rows.append(dict(model=name, fold=te_s,
                         MAE=round(np.mean(np.abs(te.fp_total.values - p)), 2),
                         spearman=round(spearmanr(te.fp_total.values, p).correlation, 3),
                         squad_fp=round(squad_fp(p, te), 1),
                         oracle_fp=round(squad_fp(te.fp_total.values, te), 1)))
res = pd.DataFrame(rows)
res["ratio"] = (res.squad_fp / res.oracle_fp).round(3)
pd.set_option("display.width", 220)
print(res.to_string(index=False))
print("\nMean over 3 folds:\n", res.groupby("model")[["MAE", "spearman", "ratio"]].mean().round(3).sort_values("MAE"))
res.to_csv("06_loocv_results.csv", index=False)
