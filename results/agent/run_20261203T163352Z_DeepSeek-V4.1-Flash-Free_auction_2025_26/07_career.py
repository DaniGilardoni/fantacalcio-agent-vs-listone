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
auc = pd.read_csv("data/auction.csv")
SEASONS = sorted(hist["season"].unique())
SIDX = {s: i for i, s in enumerate(SEASONS)}
SIDX["2025_26"] = len(SEASONS)


def prep(df):
    d = df.copy()
    pv = d["pv_prev"].replace(0, np.nan)
    d["gf_pg"] = d["gf_prev"] / pv
    d["openplay_rate_prev"] = d["openplay_rate_prev"].fillna(0)
    d["pen_share_prev"] = d["pen_share_prev"].fillna(0)
    d["pen_saved_prev"] = d["pen_saved_prev"].fillna(0)
    d["gs_rate_prev"] = d["gs_rate_prev"].fillna(0)
    d["prev_fp"] = d["fm_prev"] * d["pv_prev"]
    d["prev_fp_sqrt"] = np.sqrt(d["prev_fp"])
    return d


H = prep(hist)
A = prep(auc)


def career_block(target_df, panel, max_excl_season_idx):
    """For each target row, summarise panel rows of same player with season_idx < row_idx
    and season_idx < max_excl_season_idx. max_excl_season_idx = row_idx for career_all,
    row_idx-1 for career_old."""
    grp = {}
    for key, g in panel.groupby("player_key"):
        grp[key] = g
    out = {c: [] for c in ["n_prior", "career_pv_mean", "career_pv_max", "career_fm_mean",
                           "career_fm_w", "career_fp_mean", "career_fp_max", "career_fm_max"]}
    for _, r in target_df.iterrows():
        g = grp.get(r["player_key"])
        ri = SIDX[r["season"]]
        limit = ri if max_excl_season_idx is None else min(ri, max_excl_season_idx)
        if g is None:
            p = panel.iloc[0:0]
        else:
            p = g[g["season"].map(SIDX) < limit]
        pv_ok = p["pv"] > 0
        fm_ok = p["fm"].notna()
        n = len(p)
        out["n_prior"].append(n)
        out["career_pv_mean"].append(p["pv"].mean() if n else np.nan)
        out["career_pv_max"].append(p["pv"].max() if n else np.nan)
        out["career_fm_mean"].append(p.loc[fm_ok, "fm"].mean() if fm_ok.any() else np.nan)
        out["career_fm_w"].append((p.loc[pv_ok, "fm"] * p.loc[pv_ok, "pv"]).sum() /
                                  p.loc[pv_ok, "pv"].sum() if pv_ok.any() else np.nan)
        out["career_fp_mean"].append(p["fp_total"].mean() if n else np.nan)
        out["career_fp_max"].append(p["fp_total"].max() if n else np.nan)
        out["career_fm_max"].append(p.loc[fm_ok, "fm"].max() if fm_ok.any() else np.nan)
    cb = pd.DataFrame(out, index=target_df.index)
    return cb


# Build both variants on history (for CV) and auction (for final)
for name, excl in [("all", None), ("old", "minus1")]:
    def lim_for_hist(row_idx):
        return row_idx if excl is None else row_idx - 1
    # history: use per-row limit, so call a variant that takes vector limits
    grp = {k: g for k, g in H.groupby("player_key")}
    out = {c: [] for c in ["n_prior", "career_pv_mean", "career_pv_max", "career_fm_mean",
                           "career_fm_w", "career_fp_mean", "career_fp_max", "career_fm_max"]}
    for _, r in H.iterrows():
        g = grp.get(r["player_key"])
        ri = SIDX[r["season"]]
        limit = ri if excl is None else ri - 1
        p = g[g["season"].map(SIDX) < limit] if g is not None else H.iloc[0:0]
        pv_ok = p["pv"] > 0
        fm_ok = p["fm"].notna()
        n = len(p)
        out["n_prior"].append(n)
        out["career_pv_mean"].append(p["pv"].mean() if n else np.nan)
        out["career_pv_max"].append(p["pv"].max() if n else np.nan)
        out["career_fm_mean"].append(p.loc[fm_ok, "fm"].mean() if fm_ok.any() else np.nan)
        out["career_fm_w"].append((p.loc[pv_ok, "fm"] * p.loc[pv_ok, "pv"]).sum() /
                                  p.loc[pv_ok, "pv"].sum() if pv_ok.any() else np.nan)
        out["career_fp_mean"].append(p["fp_total"].mean() if n else np.nan)
        out["career_fp_max"].append(p["fp_total"].max() if n else np.nan)
        out["career_fm_max"].append(p.loc[fm_ok, "fm"].max() if fm_ok.any() else np.nan)
    cb = pd.DataFrame(out, index=H.index)
    for c in cb.columns:
        H[f"{c}_{name}"] = cb[c]
    # auction: all history before 2025_26; old excludes 2024_25 (season idx 4)
    limit_auc = SIDX["2025_26"] if excl is None else SIDX["2025_26"] - 1
    cbA = career_block(A, H, limit_auc)
    for c in cbA.columns:
        A[f"{c}_{name}"] = cbA[c]

print("=== career feature availability (history) ===")
print(H.groupby("season")[[f"n_prior_all", f"n_prior_old"]].agg(["mean", "min", "max"]).round(2))
print("\n=== career feature availability (auction) ===")
print(A[[f"n_prior_all", f"n_prior_old"]].describe().round(2))

BASE = ["qt_i", "log_qt_i", "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev",
        "pen_taken_prev", "ass_prev", "gs_prev", "pen_saved_prev", "openplay_rate_prev",
        "pen_share_prev", "gs_rate_prev", "gf_pg", "prev_fp", "prev_fp_sqrt"]
CAREER = ["n_prior", "career_pv_mean", "career_pv_max", "career_fm_mean",
          "career_fm_w", "career_fp_mean", "career_fp_max", "career_fm_max"]
CAT = ["role", "price_tier"]


def design(tr, te, feats):
    ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(tr[CAT])
    Xtr = np.hstack([tr[feats].to_numpy(float), ohe.transform(tr[CAT])])
    Xte = np.hstack([te[feats].to_numpy(float), ohe.transform(te[CAT])])
    imp = SimpleImputer(strategy="median").fit(Xtr)
    Xtr, Xte = imp.transform(Xtr), imp.transform(Xte)
    sc = StandardScaler().fit(Xtr)
    return sc.transform(Xtr), sc.transform(Xte)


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


FEATSETS = {
    "base": BASE,
    "career_all": BASE + [f"{c}_all" for c in CAREER],
    "career_old": BASE + [f"{c}_old" for c in CAREER],
    "career_all_old": BASE + [f"{c}_all" for c in CAREER] + [f"{c}_old" for c in CAREER],
}
# expanding-window tests
TEST_SEASONS = ["2022_23", "2023_24", "2024_25"]
met_rows, sq_rows = [], []
for fs_name, feats in FEATSETS.items():
    for mdl in ["huber", "ridge"]:
        for held in TEST_SEASONS:
            tr = H[H["season"].map(SIDX) < SIDX[held]].reset_index(drop=True)
            te = H[H["season"] == held].reset_index(drop=True)
            Xtr, Xte = design(tr, te, feats)
            if mdl == "ridge":
                m = RidgeCV(alphas=[0.1, 1, 3, 10, 30, 100, 300, 1000]).fit(Xtr, tr["fp_total"])
            else:
                m = HuberRegressor(alpha=1e-3, epsilon=1.35, max_iter=3000).fit(Xtr, tr["fp_total"])
            p = np.clip(m.predict(Xte), 0, 330)
            y = te["fp_total"].to_numpy(float)
            x = optimise_squad(te, p); xo = optimise_squad(te, y)
            met_rows.append(dict(feats=fs_name, model=mdl, held=held, n_train=len(tr),
                                 mae=mean_absolute_error(y, p),
                                 rmse=mean_squared_error(y, p) ** 0.5,
                                 r2=r2_score(y, p), spearman=spearmanr(y, p).statistic))
            sq_rows.append(dict(feats=fs_name, model=mdl, held=held,
                                actual_total=float(y[x == 1].sum()),
                                oracle_total=float(y[xo == 1].sum()),
                                regret=float(y[xo == 1].sum() - y[x == 1].sum())))
            print(f"{fs_name:16s} {mdl:6s} {held} n_tr {len(tr):4d} MAE {mean_absolute_error(y, p):5.1f} "
                  f"R2 {r2_score(y, p):.3f} rho {spearmanr(y, p).statistic:.3f} squad {y[x == 1].sum():.0f}")
met = pd.DataFrame(met_rows); sq = pd.DataFrame(sq_rows)
print("\n=== expanding-window CV aggregate ===")
print(met.groupby(["feats", "model"])[["mae", "rmse", "r2", "spearman"]].mean().round(3).sort_values("mae"))
print("\n=== expanding-window squad aggregate ===")
print(sq.groupby(["feats", "model"])[["actual_total", "regret"]].mean().round(1).sort_values("actual_total", ascending=False))
met.to_csv("workspace/career_cv_metrics.csv", index=False)
sq.to_csv("workspace/career_cv_squad.csv", index=False)
print("\nwrote workspace/career_cv_metrics.csv, workspace/career_cv_squad.csv")
