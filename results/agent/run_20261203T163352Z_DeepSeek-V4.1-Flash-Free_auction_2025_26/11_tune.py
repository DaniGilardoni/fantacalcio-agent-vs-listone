import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.stats import spearmanr
from sklearn.linear_model import HuberRegressor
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

FEATSETS = {
    "F1": (RAW + DERIVED + PREVFP, ["role", "price_tier"]),
    "F2_no_qt": ([c for c in RAW if c != "qt_i"] + DERIVED + PREVFP, ["role", "price_tier"]),
    "F3_no_tier": (RAW + DERIVED + PREVFP, ["role"]),
    "F4_no_sqrt": (RAW + DERIVED + ["prev_fp"], ["role", "price_tier"]),
    "F5_noderived": (RAW + PREVFP, ["role", "price_tier"]),
    "F6_raw_prevfp": (RAW + ["prev_fp"], ["role", "price_tier"]),
}


def design(tr, te, feats, cats):
    ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(tr[cats])
    Xtr = np.hstack([tr[feats].to_numpy(float), ohe.transform(tr[cats])])
    Xte = np.hstack([te[feats].to_numpy(float), ohe.transform(te[cats])])
    imp = SimpleImputer(strategy="median").fit(Xtr)
    Xtr, Xte = imp.transform(Xtr), imp.transform(Xte)
    sc = StandardScaler().fit(Xtr)
    return sc.transform(Xtr), sc.transform(Xte)


rows = []
for fs_name, (feats, cats) in FEATSETS.items():
    for alpha in [1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0, 10.0]:
        for eps in [1.0, 1.2, 1.35, 1.5, 1.8, 2.0]:
            ms = []
            for held in SEASONS:
                tr = H[H["season"] != held].reset_index(drop=True)
                te = H[H["season"] == held].reset_index(drop=True)
                Xtr, Xte = design(tr, te, feats, cats)
                m = HuberRegressor(alpha=alpha, epsilon=eps, max_iter=5000).fit(Xtr, tr["fp_total"])
                p = np.clip(m.predict(Xte), 0, 330)
                y = te["fp_total"].to_numpy(float)
                ms.append((mean_absolute_error(y, p), mean_squared_error(y, p) ** 0.5,
                           r2_score(y, p), spearmanr(y, p).statistic))
            a = np.array(ms)
            rows.append(dict(feats=fs_name, alpha=alpha, eps=eps, mae=a[:, 0].mean(),
                             rmse=a[:, 1].mean(), r2=a[:, 2].mean(), spearman=a[:, 3].mean()))
    print("done", fs_name)

R = pd.DataFrame(rows).sort_values("mae")
print("\n=== top 25 by LOSO MAE ===")
print(R.head(25).round(3).to_string(index=False))
print("\n=== top 10 by LOSO spearman ===")
print(R.sort_values("spearman", ascending=False).head(10).round(3).to_string(index=False))
R.to_csv("workspace/huber_tuning.csv", index=False)

# squad sim for top 8 distinct configs by MAE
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


squad_rows = []
for _, cfg in R.head(8).iterrows():
    feats, cats = FEATSETS[cfg["feats"]]
    for held in SEASONS:
        tr = H[H["season"] != held].reset_index(drop=True)
        te = H[H["season"] == held].reset_index(drop=True)
        Xtr, Xte = design(tr, te, feats, cats)
        m = HuberRegressor(alpha=cfg["alpha"], epsilon=cfg["eps"], max_iter=5000).fit(Xtr, tr["fp_total"])
        p = np.clip(m.predict(Xte), 0, 330)
        y = te["fp_total"].to_numpy(float)
        x = optimise_squad(te, p); xo = optimise_squad(te, y)
        squad_rows.append(dict(feats=cfg["feats"], alpha=cfg["alpha"], eps=cfg["eps"], held=held,
                               actual_total=float(y[x == 1].sum()),
                               oracle_total=float(y[xo == 1].sum()),
                               regret=float(y[xo == 1].sum() - y[x == 1].sum())))
S = pd.DataFrame(squad_rows)
print("\n=== squad sim for top-8 MAE configs ===")
print(S.groupby(["feats", "alpha", "eps"])[["actual_total", "regret"]].mean().round(1).sort_values("actual_total", ascending=False))
S.to_csv("workspace/huber_tuning_squad.csv", index=False)
print("\nwrote workspace/huber_tuning.csv, workspace/huber_tuning_squad.csv")
