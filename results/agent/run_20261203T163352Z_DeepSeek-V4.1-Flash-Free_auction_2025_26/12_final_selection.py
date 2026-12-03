import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.stats import spearmanr
from sklearn.linear_model import HuberRegressor, RidgeCV
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

RNG = 42
pd.set_option("display.width", 220)
pd.set_option("display.max_columns", 100)

hist = pd.read_csv("data/history.csv")
SEASONS = sorted(hist["season"].unique())


def prep(df):
    d = df.copy()
    pv = d["pv_prev"].replace(0, np.nan)
    d["gf_pg"] = d["gf_prev"] / pv
    d["ass_pg"] = d["ass_prev"] / pv
    d["gs_pg"] = d["gs_prev"] / pv
    d["pen_goals_pg"] = d["pen_goals_prev"] / pv
    d["pen_conv"] = np.where(d["pen_taken_prev"] > 0,
                             d["pen_goals_prev"] / d["pen_taken_prev"], 0.0)
    d["openplay_rate_prev"] = d["openplay_rate_prev"].fillna(0)
    d["pen_share_prev"] = d["pen_share_prev"].fillna(0)
    d["pen_saved_prev"] = d["pen_saved_prev"].fillna(0)
    d["gs_rate_prev"] = d["gs_rate_prev"].fillna(0)
    d["prev_fp"] = d["fm_prev"] * d["pv_prev"]
    d["prev_fp_sqrt"] = np.sqrt(d["prev_fp"])
    return d


H = prep(hist)
RAW = ["qt_i", "log_qt_i", "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev",
       "pen_taken_prev", "ass_prev", "gs_prev", "pen_saved_prev", "openplay_rate_prev",
       "pen_share_prev", "gs_rate_prev"]
DERIVED = ["gf_pg", "ass_pg", "gs_pg", "pen_goals_pg", "pen_conv"]
PREVFP = ["prev_fp", "prev_fp_sqrt"]

FSETS = {
    "F1": (RAW + DERIVED + PREVFP, ["role", "price_tier"]),
    "F4": (RAW + DERIVED + ["prev_fp"], ["role", "price_tier"]),
    "F5": (RAW + PREVFP, ["role", "price_tier"]),
}


def design(tr, te, feats, cats):
    ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(tr[cats])
    Xtr = np.hstack([tr[feats].to_numpy(float), ohe.transform(tr[cats])])
    Xte = np.hstack([te[feats].to_numpy(float), ohe.transform(te[cats])])
    imp = SimpleImputer(strategy="median").fit(Xtr)
    Xtr, Xte = imp.transform(Xtr), imp.transform(Xte)
    sc = StandardScaler().fit(Xtr)
    return sc.transform(Xtr), sc.transform(Xte)


CFG = {
    "A_F1_a1e-3_e1.2": ("F1", "huber", 1e-3, 1.2),
    "B_F5_a1e-5_e1.2": ("F5", "huber", 1e-5, 1.2),
    "C_F5_a1e-3_e1.2": ("F5", "huber", 1e-3, 1.2),
    "D_F4_a1e-2_e1.5": ("F4", "huber", 1e-2, 1.5),
    "E_ridge_base": (None, "ridge", None, None),
}


def predict_cfg(cfg, tr, te):
    fs, kind, alpha, eps = cfg
    if kind == "ridge":
        feats, cats = FSETS["F5"]
        Xtr, Xte = design(tr, te, feats, cats)
        m = RidgeCV(alphas=[0.1, 1, 3, 10, 30, 100, 300, 1000]).fit(Xtr, tr["fp_total"])
    else:
        feats, cats = FSETS[fs]
        Xtr, Xte = design(tr, te, feats, cats)
        m = HuberRegressor(alpha=alpha, epsilon=eps, max_iter=5000).fit(Xtr, tr["fp_total"])
    return np.clip(m.predict(Xte), 0, 330)


PLAYERS = {"P": 3, "D": 8, "C": 8, "A": 6}


def optimise_squad(df, values, budget=500):
    n = len(df)
    rr, lb, ub = [], [], []
    for role, quota in PLAYERS.items():
        rr.append((df["role"] == role).to_numpy(float)); lb.append(quota); ub.append(quota)
    rr.append(df["qt_i"].to_numpy(float)); lb.append(0); ub.append(budget)
    res = milp(c=-np.asarray(values, float), constraints=LinearConstraint(np.vstack(rr), lb, ub),
               integrality=np.ones(n), bounds=Bounds(0, 1))
    if not res.success:
        raise RuntimeError(res.message)
    return np.rint(res.x).astype(int)


rows = []
for held in SEASONS:
    tr = H[H["season"] != held].reset_index(drop=True)
    te = H[H["season"] == held].reset_index(drop=True)
    y = te["fp_total"].to_numpy(float)
    preds = {}
    for name, cfg in CFG.items():
        preds[name] = predict_cfg(cfg, tr, te)
    # ensembles: z-score each then average; and average of within-role ranks
    Z = np.column_stack([(preds[k] - preds[k].mean()) / preds[k].std() for k in CFG])
    preds["F_ens_z"] = Z.mean(axis=1)
    # rescale ensemble to A's mean/sd
    preds["F_ens_z"] = preds["F_ens_z"] * preds["A_F1_a1e-3_e1.2"].std() + preds["A_F1_a1e-3_e1.2"].mean()
    Rk = []
    for k in CFG:
        s = pd.Series(preds[k])
        Rk.append(s.groupby(te["role"].to_numpy()).rank(pct=True).to_numpy())
    preds["G_ens_rolepct"] = np.column_stack(Rk).mean(axis=1)
    preds["H_ens_3"] = (preds["A_F1_a1e-3_e1.2"] + preds["B_F5_a1e-5_e1.2"] +
                        preds["C_F5_a1e-3_e1.2"]) / 3

    for name, p in preds.items():
        x = optimise_squad(te, p); xo = optimise_squad(te, y)
        rows.append(dict(model=name, held=held,
                         mae=mean_absolute_error(y, p), rmse=mean_squared_error(y, p) ** 0.5,
                         r2=r2_score(y, p), spearman=spearmanr(y, p).statistic,
                         actual_total=float(y[x == 1].sum()),
                         oracle_total=float(y[xo == 1].sum()),
                         regret=float(y[xo == 1].sum() - y[x == 1].sum()),
                         pred_total=float(p[x == 1].sum()), spend=float(te.loc[x == 1, "qt_i"].sum())))
    print("done", held)

R = pd.DataFrame(rows)
print("\n=== shortlist aggregate ===")
print(R.groupby("model")[["mae", "rmse", "r2", "spearman", "actual_total", "regret"]]
      .mean().round(2).sort_values("actual_total", ascending=False))
print("\n=== per-season squad totals ===")
print(R.pivot(index="held", columns="model", values="actual_total").round(0).to_string())
R.to_csv("workspace/final_shortlist_cv.csv", index=False)
print("\nwrote workspace/final_shortlist_cv.csv")
