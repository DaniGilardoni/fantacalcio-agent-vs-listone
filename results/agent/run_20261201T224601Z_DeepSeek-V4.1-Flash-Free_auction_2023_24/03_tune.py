"""03_tune.py - tune ridge variants and evaluate via both MAE and a squad-selection proxy."""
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

# season-role centering baseline helper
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

def design(df, interaction=False):
    d = featurize(df)
    X = d[BASE + ROLES].astype(float).values
    if interaction:
        inter = []
        for r in ROLES:
            inter.append((d[BASE].astype(float).values * d[[r]].values))
        X = np.hstack([X] + inter)
    return X, d

def fit_ridge(train, test, alpha=3.0, interaction=False, log=False):
    Xtr, dtr = design(train, interaction); Xte, dte = design(test, interaction)
    imp = SimpleImputer(strategy="median").fit(Xtr)
    sc = StandardScaler().fit(imp.transform(Xtr))
    A = sc.transform(imp.transform(Xtr)); B = sc.transform(imp.transform(Xte))
    y = np.log1p(dtr.fp_total.values) if log else dtr.fp_total.values
    mdl = Ridge(alpha=alpha).fit(A, y)
    p = mdl.predict(B)
    return np.expm1(p) if log else p

def fit_twopart(train, test, alpha=3.0, log=False):
    Xtr, dtr = design(train); Xte, dte = design(test)
    imp = SimpleImputer(strategy="median").fit(Xtr)
    sc = StandardScaler().fit(imp.transform(Xtr))
    A = sc.transform(imp.transform(Xtr)); B = sc.transform(imp.transform(Xte))
    pos = dtr.pv.values > 0
    clf = LogisticRegression(C=0.3, max_iter=2000).fit(A, pos.astype(int))
    ppos = clf.predict_proba(B)[:, 1]
    pv_hat = np.clip(Ridge(alpha=alpha).fit(A[pos], dtr.pv.values[pos]).predict(B), 1, 38)
    fm_hat = np.clip(Ridge(alpha=alpha).fit(A[pos], dtr.fm.values[pos]).predict(B), 1, 12)
    p = ppos * pv_hat * fm_hat
    return np.expm1(np.log1p(p)) if log else p

# ---------- squad-selection proxy ----------
def squad_fp(pred, d, budget=500, quotas={"P": 3, "D": 8, "C": 8, "A": 6}):
    n = len(d)
    cost = d.qt_i.values.astype(float)
    val = -np.asarray(pred, dtype=float)  # minimize negative
    cons = [LinearConstraint(cost.reshape(1, -1), -np.inf, budget)]
    for r, q in quotas.items():
        mask = (d.role.values == r).astype(float).reshape(1, -1)
        cons.append(LinearConstraint(mask, q, q))
    res = milp(c=val, constraints=cons, integrality=np.ones(n),
               bounds=Bounds(0, 1))
    if not res.success:
        return None, None
    sel = res.x > 0.5
    return d.fp_total.values[sel].sum(), d[sel]

FOLDS = [(["2020_21"], "2021_22"), (["2020_21", "2021_22"], "2022_23")]

def evaluate(fn, label):
    out = []
    for tr_s, te_s in FOLDS:
        tr = H[H.season.isin(tr_s)]; te = H[H.season == te_s].reset_index(drop=True)
        p = np.clip(fn(tr, te), 0, None)
        mae = np.mean(np.abs(te.fp_total.values - p))
        sp = spearmanr(te.fp_total.values, p).correlation
        sfp, _ = squad_fp(p, te)
        ofp, _ = squad_fp(te.fp_total.values, te)
        out.append(dict(model=label, fold=te_s, MAE=round(mae, 2),
                        spearman=round(sp, 3),
                        squad_fp=round(sfp, 1) if sfp else None,
                        oracle_fp=round(ofp, 1) if ofp else None,
                        ratio=round(sfp / ofp, 3) if sfp and ofp else None))
    return out

rows = []
for alpha in [1, 2, 3, 5, 8, 12, 20]:
    rows += evaluate(lambda tr, te, a=alpha: fit_ridge(tr, te, a), f"ridge_a{alpha}")
for alpha in [3, 5, 8]:
    rows += evaluate(lambda tr, te, a=alpha: fit_ridge(tr, te, a, interaction=True), f"ridgeInt_a{alpha}")
for alpha in [3, 5, 8]:
    rows += evaluate(lambda tr, te, a=alpha: fit_ridge(tr, te, a, log=True), f"ridgeLog_a{alpha}")
for alpha in [3, 5, 8]:
    rows += evaluate(lambda tr, te, a=alpha: fit_twopart(tr, te, a), f"twopart_a{alpha}")

res = pd.DataFrame(rows)
pd.set_option("display.width", 220)
print(res.to_string(index=False))
agg = res.groupby("model")[["MAE", "spearman", "ratio"]].mean().round(3).sort_values("MAE")
print("\nMean metrics across folds:\n", agg)
res.to_csv("03_tune_results.csv", index=False)
