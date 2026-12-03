import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.stats import spearmanr
from sklearn.linear_model import RidgeCV, HuberRegressor, LinearRegression
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.impute import SimpleImputer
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
FEATS_BASE = BASE
FEATS_FP = BASE + ["prev_fp", "prev_fp_sqrt"]
CAT = ["role", "price_tier"]
ALPHAS = [0.1, 1, 3, 10, 30, 100, 300, 1000]


def design(tr, te, feats, scale=True):
    ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(tr[CAT])
    Xtr = np.hstack([tr[feats].to_numpy(float), ohe.transform(tr[CAT])])
    Xte = np.hstack([te[feats].to_numpy(float), ohe.transform(te[CAT])])
    imp = SimpleImputer(strategy="median").fit(Xtr)
    Xtr, Xte = imp.transform(Xtr), imp.transform(Xte)
    if scale:
        sc = StandardScaler().fit(Xtr)
        Xtr, Xte = sc.transform(Xtr), sc.transform(Xte)
    return Xtr, Xte


def fit_model(name, tr, te):
    if name == "huber_fp":
        Xtr, Xte = design(tr, te, FEATS_FP)
        m = HuberRegressor(alpha=1e-3, epsilon=1.35, max_iter=3000).fit(Xtr, tr["fp_total"])
    elif name == "ridge_base":
        Xtr, Xte = design(tr, te, FEATS_BASE)
        m = RidgeCV(alphas=ALPHAS).fit(Xtr, tr["fp_total"])
    return np.clip(m.predict(Xte), 0, 330)


# OOF predictions
oof = []
for held in SEASONS:
    tr = H[H["season"] != held].reset_index(drop=True)
    te = H[H["season"] == held].reset_index(drop=True)
    for model in ["huber_fp", "ridge_base"]:
        p = fit_model(model, tr, te)
        oof.append(pd.DataFrame({"season": held, "model": model, "player_key": te["player_key"],
                                 "role": te["role"], "qt_i": te["qt_i"],
                                 "y": te["fp_total"], "pred": p}))
O = pd.concat(oof, ignore_index=True)

print("=== OOF calibration actual = a + b*pred (all rows, by model) ===")
for model, g in O.groupby("model"):
    lr = LinearRegression().fit(g[["pred"]], g["y"])
    print(model, "intercept", round(lr.intercept_, 2), "slope", round(lr.coef_[0], 3),
          "R2", round(lr.score(g[["pred"]], g["y"]), 3))
print("\n=== OOF calibration by role ===")
for (model, role), g in O.groupby(["model", "role"]):
    lr = LinearRegression().fit(g[["pred"]], g["y"])
    print(f"{model:10s} {role} a={lr.intercept_:7.2f} b={lr.coef_[0]:.3f}")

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


# Leave-one-season-out calibration fit on OTHER seasons' OOF, apply to held
rows = []
for model in ["huber_fp", "ridge_base"]:
    for mode in ["uncal", "linear_global", "linear_role", "affine_global"]:
        for held in SEASONS:
            g = O[(O["model"] == model) & (O["season"] == held)].reset_index(drop=True)
            cal = O[(O["model"] == model) & (O["season"] != held)]
            if mode == "uncal":
                p = g["pred"].to_numpy()
            elif mode == "linear_global":
                lr = LinearRegression().fit(cal[["pred"]], cal["y"])
                p = np.clip(lr.predict(g[["pred"]]), 0, 330)
            elif mode == "affine_global":
                # slope only (through origin) plus intercept fixed to 0
                b = (cal["pred"] * cal["y"]).sum() / (cal["pred"] ** 2).sum()
                p = np.clip(b * g["pred"].to_numpy(), 0, 330)
            else:
                p = g["pred"].to_numpy().copy()
                for role in ["P", "D", "C", "A"]:
                    idx = g["role"] == role
                    c = cal[cal["role"] == role]
                    if len(c) > 10:
                        lr = LinearRegression().fit(c[["pred"]], c["y"])
                        p[idx] = lr.predict(g.loc[idx, ["pred"]])
                p = np.clip(p, 0, 330)
            y = g["y"].to_numpy()
            x = optimise_squad(g, p); xo = optimise_squad(g, y)
            rows.append(dict(model=model, mode=mode, held=held,
                             mae=mean_absolute_error(y, p), rmse=mean_squared_error(y, p) ** 0.5,
                             r2=r2_score(y, p), spearman=spearmanr(y, p).statistic,
                             actual_total=float(y[x == 1].sum()),
                             oracle_total=float(y[xo == 1].sum()),
                             regret=float(y[xo == 1].sum() - y[x == 1].sum()),
                             pred_total=float(p[x == 1].sum()), spend=float(g.loc[x == 1, "qt_i"].sum())))

R = pd.DataFrame(rows)
print("\n=== calibrated predictions, aggregate ===")
print(R.groupby(["model", "mode"])[["mae", "rmse", "r2", "spearman", "actual_total", "regret", "pred_total"]]
      .mean().round(1).sort_values("actual_total", ascending=False))
print("\n=== per season actual squad total ===")
print(R.pivot_table(index="held", columns=["model", "mode"], values="actual_total").round(0).to_string())
R.to_csv("workspace/calibration_cv.csv", index=False)
O.to_csv("workspace/oof_predictions.csv", index=False)
print("\nwrote workspace/calibration_cv.csv, workspace/oof_predictions.csv")
