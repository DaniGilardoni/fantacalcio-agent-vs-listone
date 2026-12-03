import numpy as np
import pandas as pd
from scipy.stats import spearmanr, pearsonr
from sklearn.linear_model import LinearRegression, RidgeCV
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.preprocessing import OneHotEncoder

pd.set_option("display.width", 200)
pd.set_option("display.max_columns", 80)

hist = pd.read_csv("data/history.csv")
SEASONS = sorted(hist["season"].unique())

# correlations of consecutive-season stats
h = hist.sort_values(["player_key", "season"]).copy()
h["season_idx"] = h["season"].map({s: i for i, s in enumerate(SEASONS)})
h["next_season_idx"] = h["season_idx"] + 1
nxt = h[["player_key", "season_idx", "fm", "pv", "fp_total", "role"]].rename(
    columns={"season_idx": "next_season_idx", "fm": "fm_next", "pv": "pv_next",
             "fp_total": "fp_next", "role": "role_next"})
pair = h.merge(nxt, on=["player_key", "next_season_idx"], how="inner")
print("=== consecutive-season pairs:", len(pair), "===")
for a, b in [("fm", "fm_next"), ("pv", "pv_next"), ("fp_total", "fp_next")]:
    sub = pair[[a, b]].dropna()
    print(f"{a} -> {b}: n={len(sub)} pearson={pearsonr(sub[a], sub[b]).statistic:.3f} "
          f"spearman={spearmanr(sub[a], sub[b]).statistic:.3f}")

print("\n=== by role: fp_total persistence ===")
for role, g in pair.groupby("role"):
    sub = g[["fp_total", "fp_next"]].dropna()
    print(role, "n", len(sub), "pearson", round(pearsonr(sub["fp_total"], sub["fp_next"]).statistic, 3),
          "spearman", round(spearmanr(sub["fp_total"], sub["fp_next"]).statistic, 3))

print("\n=== variance of target and simple LOSO models ===")
# simple models evaluated with LOSO (no training needed for role mean uses train mean)
rows = []
for held in SEASONS:
    tr = hist[hist["season"] != held]
    te = hist[hist["season"] == held]
    y = te["fp_total"].to_numpy()
    preds = {}
    preds["global_mean"] = np.full(len(te), tr["fp_total"].mean())
    preds["role_mean"] = te["role"].map(tr.groupby("role")["fp_total"].mean()).to_numpy()
    preds["prev_fp"] = (te["fm_prev"] * te["pv_prev"]).to_numpy()
    # linear on qt only, per role via one-hot interaction
    Xtr = np.column_stack([tr["log_qt_i"], (tr["role"] == "D"), (tr["role"] == "C"), (tr["role"] == "A")])
    Xte = np.column_stack([te["log_qt_i"], (te["role"] == "D"), (te["role"] == "C"), (te["role"] == "A")])
    m = LinearRegression().fit(Xtr, tr["fp_total"])
    preds["logqt_role"] = m.predict(Xte)
    for name, p in preds.items():
        rows.append(dict(model=name, season=held, mae=mean_absolute_error(y, p),
                         r2=r2_score(y, p), spearman=spearmanr(y, p).statistic))
simple = pd.DataFrame(rows)
print(simple.groupby("model")[["mae", "r2", "spearman"]].mean().round(3).sort_values("mae"))

# best full linear model R2 ceiling under LOSO
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer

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
    return d

H = prep(hist)
nums = ["qt_i", "log_qt_i", "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev",
        "pen_taken_prev", "ass_prev", "gs_prev", "pen_saved_prev", "openplay_rate_prev",
        "pen_share_prev", "gs_rate_prev", "gf_pg", "ass_pg", "gs_pg", "prev_fp"]
rows = []
for held in SEASONS:
    tr = H[H["season"] != held]; te = H[H["season"] == held]
    ohe = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(tr[["role", "price_tier"]])
    Xtr = np.hstack([tr[nums].to_numpy(float), ohe.transform(tr[["role", "price_tier"]])])
    Xte = np.hstack([te[nums].to_numpy(float), ohe.transform(te[["role", "price_tier"]])])
    imp = SimpleImputer(strategy="median").fit(Xtr)
    sc = StandardScaler().fit(imp.transform(Xtr))
    Xtr, Xte = sc.transform(imp.transform(Xtr)), sc.transform(imp.transform(Xte))
    # add role interactions
    Xtr_parts = [Xtr]; Xte_parts = [Xte]
    for r in ["A", "C", "D", "P"]:
        Xtr_parts.append(tr[nums].to_numpy(float) * (tr["role"] == r).to_numpy(float)[:, None])
        Xte_parts.append(te[nums].to_numpy(float) * (te["role"] == r).to_numpy(float)[:, None])
    Xtr2 = np.hstack(Xtr_parts); Xte2 = np.hstack(Xte_parts)
    m = RidgeCV(alphas=[1, 10, 100, 1000, 10000]).fit(Xtr2, tr["fp_total"])
    p = np.clip(m.predict(Xte2), 0, 330)
    rows.append(dict(season=held, mae=mean_absolute_error(te["fp_total"], p),
                     rmse=mean_squared_error(te["fp_total"], p) ** 0.5,
                     r2=r2_score(te["fp_total"], p), spearman=spearmanr(te["fp_total"], p).statistic))
full = pd.DataFrame(rows)
print("\n=== full linear + role interactions LOSO ===")
print(full.round(3).to_string(index=False))
print("means:", full[["mae", "rmse", "r2", "spearman"]].mean().round(3).to_dict())

simple.to_csv("workspace/simple_model_comparison.csv", index=False)
full.to_csv("workspace/full_linear_cv.csv", index=False)
print("\nwrote workspace/simple_model_comparison.csv, workspace/full_linear_cv.csv")
