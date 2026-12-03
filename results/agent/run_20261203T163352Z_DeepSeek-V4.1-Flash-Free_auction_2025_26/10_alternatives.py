import warnings
warnings.filterwarnings("ignore")
import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.stats import spearmanr
from sklearn.linear_model import (RidgeCV, HuberRegressor, QuantileRegressor,
                                  TweedieRegressor, Ridge)
from sklearn.ensemble import HistGradientBoostingRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
from sklearn.compose import TransformedTargetRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

RNG = 42
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 80)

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
BASE = ["qt_i", "log_qt_i", "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev",
        "pen_taken_prev", "ass_prev", "gs_prev", "pen_saved_prev", "openplay_rate_prev",
        "pen_share_prev", "gs_rate_prev", "gf_pg", "ass_pg", "pen_goals_pg", "gs_pg", "pen_conv"]
FEATS_FP = BASE + ["prev_fp", "prev_fp_sqrt"]
CAT = ["role", "price_tier"]
ALPHAS = [0.1, 1, 3, 10, 30, 100, 300, 1000]


def design(tr, te, scale=True):
    ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(tr[CAT])
    Xtr = np.hstack([tr[FEATS_FP].to_numpy(float), ohe.transform(tr[CAT])])
    Xte = np.hstack([te[FEATS_FP].to_numpy(float), ohe.transform(te[CAT])])
    imp = SimpleImputer(strategy="median").fit(Xtr)
    Xtr, Xte = imp.transform(Xtr), imp.transform(Xte)
    if scale:
        sc = StandardScaler().fit(Xtr)
        Xtr, Xte = sc.transform(Xtr), sc.transform(Xte)
    return Xtr, Xte


def fit_predict(name, tr, te):
    Xtr, Xte = design(tr, te, scale=name not in ["gbr_abs"])
    if name == "huber_fp":
        m = HuberRegressor(alpha=1e-3, epsilon=1.35, max_iter=3000).fit(Xtr, tr["fp_total"])
    elif name == "ridge_fp":
        m = RidgeCV(alphas=ALPHAS).fit(Xtr, tr["fp_total"])
    elif name == "quantile_median":
        m = QuantileRegressor(quantile=0.5, alpha=0.001, solver="highs").fit(Xtr, tr["fp_total"])
    elif name == "tweedie":
        m = TweedieRegressor(power=1.5, alpha=0.001, link="log", max_iter=2000).fit(Xtr, tr["fp_total"])
    elif name == "logtarget_ridge":
        m = TransformedTargetRegressor(regressor=RidgeCV(alphas=ALPHAS),
                                       func=np.log1p, inverse_func=np.expm1).fit(Xtr, tr["fp_total"])
    elif name == "gbr_abs":
        m = GradientBoostingRegressor(loss="absolute_error", n_estimators=400, learning_rate=0.03,
                                      max_depth=2, subsample=0.8, random_state=RNG).fit(Xtr, tr["fp_total"])
    elif name == "hgb_abs":
        m = HistGradientBoostingRegressor(loss="absolute_error", max_iter=400, learning_rate=0.05,
                                          max_leaf_nodes=15, min_samples_leaf=10,
                                          l2_regularization=1.0, random_state=RNG).fit(Xtr, tr["fp_total"])
    else:
        raise ValueError(name)
    return np.clip(m.predict(Xte), 0, 330)


PLAYERS = {"P": 3, "D": 8, "C": 8, "A": 6}


def optimise_squad(df, values, budget=500):
    n = len(df)
    rows, lb, ub = [], [], []
    for role, quota in PLAYERS.items():
        rows.append((df["role"] == role).to_numpy(float)); lb.append(quota); ub.append(quota)
    rows.append(df["qt_i"].to_numpy(float)); lb.append(0); ub.append(budget)
    res = milp(c=-np.asarray(values, float), constraints=LinearConstraint(np.vstack(rows), lb, ub),
               integrality=np.ones(n), bounds=Bounds(0, 1))
    if not res.success:
        raise RuntimeError(res.message)
    return np.rint(res.x).astype(int)


MODELS = ["huber_fp", "ridge_fp", "quantile_median", "tweedie", "logtarget_ridge", "gbr_abs", "hgb_abs"]
rows = []
for name in MODELS:
    for held in SEASONS:
        tr = H[H["season"] != held].reset_index(drop=True)
        te = H[H["season"] == held].reset_index(drop=True)
        p = fit_predict(name, tr, te)
        y = te["fp_total"].to_numpy(float)
        x = optimise_squad(te, p); xo = optimise_squad(te, y)
        rows.append(dict(model=name, held=held,
                         mae=mean_absolute_error(y, p), rmse=mean_squared_error(y, p) ** 0.5,
                         r2=r2_score(y, p), spearman=spearmanr(y, p).statistic,
                         actual_total=float(y[x == 1].sum()),
                         oracle_total=float(y[xo == 1].sum()),
                         regret=float(y[xo == 1].sum() - y[x == 1].sum()),
                         pred_total=float(p[x == 1].sum()), spend=float(te.loc[x == 1, "qt_i"].sum())))
        print(f"{name:18s} {held} MAE {rows[-1]['mae']:5.1f} rho {rows[-1]['spearman']:.3f} squad {rows[-1]['actual_total']:.0f}")

R = pd.DataFrame(rows)
print("\n=== alternative models aggregate ===")
print(R.groupby("model")[["mae", "rmse", "r2", "spearman", "actual_total", "regret"]].mean().round(2)
      .sort_values("actual_total", ascending=False))
R.to_csv("workspace/alternative_models_cv.csv", index=False)
print("\nwrote workspace/alternative_models_cv.csv")
