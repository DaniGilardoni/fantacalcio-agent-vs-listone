import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.stats import spearmanr
from sklearn.linear_model import RidgeCV, HuberRegressor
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
    d["openplay_rate_prev"] = d["openplay_rate_prev"].fillna(0)
    d["pen_share_prev"] = d["pen_share_prev"].fillna(0)
    d["pen_saved_prev"] = d["pen_saved_prev"].fillna(0)
    d["gs_rate_prev"] = d["gs_rate_prev"].fillna(0)
    d["prev_fp"] = d["fm_prev"] * d["pv_prev"]
    d["prev_fp_sqrt"] = np.sqrt(d["prev_fp"])
    return d


H = prep(hist)

COMMON = ["qt_i", "log_qt_i", "pv_prev", "fm_prev", "prev_fp", "prev_fp_sqrt"]
OUTFIELD = ["gf_pg", "ass_pg", "openplay_rate_prev", "pen_share_prev", "pen_goals_prev", "pen_taken_prev"]
GK = ["gs_rate_prev", "pen_saved_prev", "gs_prev"]
ALLBASE = COMMON + ["gf_pg", "ass_pg", "gs_pg", "openplay_rate_prev", "pen_share_prev",
                    "pen_goals_prev", "pen_taken_prev", "gs_rate_prev", "pen_saved_prev"]


def feats_for(role, variant):
    if variant == "all":
        return ALLBASE
    if role == "P":
        return COMMON + GK
    return COMMON + OUTFIELD


def design(tr, te, feats):
    # no categorical: within role, log price is continuous; keep price_tier too
    Xtr = tr[feats].to_numpy(float)
    Xte = te[feats].to_numpy(float)
    imp = SimpleImputer(strategy="median").fit(Xtr)
    Xtr, Xte = imp.transform(Xtr), imp.transform(Xte)
    sc = StandardScaler().fit(Xtr)
    return sc.transform(Xtr), sc.transform(Xte)


PLAYERS = {"P": 3, "D": 8, "C": 8, "A": 6}
ALPHAS = [1e-4, 1e-3, 1e-2, 1e-1, 1, 3, 10, 30, 100, 300]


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


met_rows, sq_rows = [], []
for variant in ["all", "tailored"]:
    for mdl in ["huber", "ridge"]:
        for eps in ([1.0, 1.35, 2.0, 3.0] if mdl == "huber" else [None]):
            for held in SEASONS:
                te = H[H["season"] == held].reset_index(drop=True)
                pred_role = {}
                for role in ["P", "D", "C", "A"]:
                    tr = H[(H["season"] != held) & (H["role"] == role)].reset_index(drop=True)
                    my_te = te[te["role"] == role].reset_index(drop=True)
                    feats = feats_for(role, variant)
                    Xtr, Xte = design(tr, my_te, feats)
                    if mdl == "ridge":
                        m = RidgeCV(alphas=ALPHAS).fit(Xtr, tr["fp_total"])
                    else:
                        # pick alpha by simple inner split on latest train season
                        best = None
                        inner_seasons = sorted(tr["season"].unique())
                        for a in [1e-4, 1e-3, 1e-2, 1e-1, 1]:
                            errs = []
                            for inner in inner_seasons[1:]:
                                itr = tr[tr["season"] != inner]
                                ite = tr[tr["season"] == inner]
                                Xi_tr, Xi_te = design(itr, ite, feats)
                                mm = HuberRegressor(alpha=a, epsilon=eps, max_iter=3000).fit(Xi_tr, itr["fp_total"])
                                errs.append(mean_absolute_error(ite["fp_total"], np.clip(mm.predict(Xi_te), 0, 330)))
                            cand = (np.mean(errs), a)
                            if best is None or cand[0] < best[0]:
                                best = cand
                        m = HuberRegressor(alpha=best[1], epsilon=eps, max_iter=3000).fit(Xtr, tr["fp_total"])
                    pred_role[role] = np.clip(m.predict(Xte), 0, 330)
                p = np.concatenate([pred_role[r] for r in te["role"]]) if False else None
                # rebuild in te order
                p = np.empty(len(te))
                for role, idx in te.groupby("role").groups.items():
                    p[list(idx)] = pred_role[role]
                y = te["fp_total"].to_numpy(float)
                x = optimise_squad(te, p); xo = optimise_squad(te, y)
                met_rows.append(dict(variant=variant, model=mdl, eps=eps, held=held,
                                     mae=mean_absolute_error(y, p),
                                     rmse=mean_squared_error(y, p) ** 0.5,
                                     r2=r2_score(y, p), spearman=spearmanr(y, p).statistic))
                sq_rows.append(dict(variant=variant, model=mdl, eps=eps, held=held,
                                    actual_total=float(y[x == 1].sum()),
                                    oracle_total=float(y[xo == 1].sum()),
                                    regret=float(y[xo == 1].sum() - y[x == 1].sum())))
        print("done", variant, mdl)

met = pd.DataFrame(met_rows); sq = pd.DataFrame(sq_rows)
print("\n=== role-specific LOSO CV aggregate ===")
print(met.groupby(["variant", "model", "eps"], dropna=False)[["mae", "rmse", "r2", "spearman"]].mean().round(3).sort_values("mae"))
print("\n=== role-specific LOSO squad aggregate ===")
print(sq.groupby(["variant", "model", "eps"], dropna=False)[["actual_total", "regret"]].mean().round(1).sort_values("actual_total", ascending=False))
met.to_csv("workspace/rolespecific_cv_metrics.csv", index=False)
sq.to_csv("workspace/rolespecific_cv_squad.csv", index=False)
print("\nwrote workspace/rolespecific_cv_metrics.csv, workspace/rolespecific_cv_squad.csv")
