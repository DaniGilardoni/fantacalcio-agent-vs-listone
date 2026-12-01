import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error
from scipy.stats import spearmanr

RS = 42
pd.set_option("display.width", 240)
pd.set_option("display.max_columns", 60)

hist = pd.read_csv("data/history.csv")
auc = pd.read_csv("data/auction.csv")
for d in (hist, auc):
    for c in ["gs_prev", "pen_saved_prev", "gs_rate_prev", "openplay_rate_prev", "pen_share_prev"]:
        d[c] = d[c].fillna(0.0)
    d["prev_fp_proxy"] = d["fm_prev"] * d["pv_prev"]
    d["att_return_prev"] = d["gf_prev"] - d["pen_goals_prev"] + d["ass_prev"]
    d["qt_pct_role_season"] = d.groupby(["season", "role"])["qt_i"].rank(pct=True)
    d["qt_z_role_season"] = d.groupby(["season", "role"])["log_qt_i"].transform(lambda s: (s - s.mean()) / s.std())

full = ["log_qt_i", "pv_prev", "fm_prev", "gf_prev", "pen_goals_prev", "pen_taken_prev",
        "ass_prev", "gs_prev", "pen_saved_prev", "openplay_rate_prev", "pen_share_prev",
        "gs_rate_prev", "prev_fp_proxy", "att_return_prev", "qt_pct_role_season", "qt_z_role_season"]
cat_cols = ["role", "price_tier"]
seasons = sorted(hist["season"].unique())
fwd = seasons[1:]
sidx = {s: i for i, s in enumerate(seasons)}


def oof_pred(num_cols, alpha, decay, window=None):
    preds = pd.Series(index=hist.index, dtype=float)
    xcols = num_cols + cat_cols
    for s in fwd:
        tr = hist[hist["season"] < s]
        if window is not None:
            tr = tr[tr["season"].map(sidx) >= sidx[s] - window]
        te = hist[hist["season"] == s]
        pre = ColumnTransformer([
            ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num_cols),
            ("cat", OneHotEncoder(handle_unknown="ignore", drop="first"), cat_cols)])
        mdl = Pipeline([("pre", pre), ("m", Ridge(alpha=alpha))])
        w = None
        if decay != 1.0:
            w = decay ** np.abs(tr["season"].map(sidx).to_numpy() - sidx[s])
        mdl.fit(tr[xcols], tr["fp_total"], m__sample_weight=w)
        preds.loc[te.index] = mdl.predict(te[xcols])
    return preds


def metrics(p):
    mask = hist["season"].isin(fwd)
    y = hist.loc[mask, "fp_total"]; pp = p[mask]
    return dict(mae=mean_absolute_error(y, pp), rmse=np.sqrt(mean_squared_error(y, pp)),
                spearman=spearmanr(y, pp).correlation)


print("=== decay / window / alpha grid (full features) ===")
rows = []
for decay in [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]:
    for alpha in [3.0, 10.0, 30.0]:
        rows.append(dict(decay=decay, alpha=alpha, window="all", **metrics(oof_pred(full, alpha, decay))))
for window in [1, 2, 3]:
    for alpha in [3.0, 10.0, 30.0]:
        rows.append(dict(decay="na", alpha=alpha, window=window, **metrics(oof_pred(full, alpha, 1.0, window))))
grid = pd.DataFrame(rows).sort_values("rmse")
print(grid.head(18).to_string(index=False))

print("\n=== ensemble of good configs ===")
configs = [(10.0, 0.7), (3.0, 0.7), (10.0, 0.8), (30.0, 0.7), (10.0, 1.0)]
ps = [oof_pred(full, a, d) for a, d in configs]
ens = pd.concat(ps, axis=1).mean(axis=1)
print("ensemble mean of 5:", metrics(ens))
print("single 10/0.7:", metrics(ps[0]))

print("\n=== calibration check on best OOF ===")
mask = hist["season"].isin(fwd)
y = hist.loc[mask, "fp_total"].to_numpy()
p = ps[0][mask].to_numpy()
A = np.vstack([np.ones_like(p), p]).T
coef, *_ = np.linalg.lstsq(A, y, rcond=None)
print("actual = %.2f + %.3f * pred" % (coef[0], coef[1]))
print("mean actual %.2f, mean pred %.2f" % (y.mean(), p.mean()))
for lo, hi in [(0, 50), (50, 100), (100, 150), (150, 200), (200, 400)]:
    m = (p >= lo) & (p < hi)
    if m.sum() > 5:
        print(f"pred bin [{lo:3d},{hi:3d}) n={m.sum():3d} actual={y[m].mean():6.1f} pred={p[m].mean():6.1f}")

print("\n=== season means of fp_total by role (history) ===")
print(hist.groupby("season")["fp_total"].agg(["mean", "std"]))
print(hist.pivot_table(index="season", columns="role", values="fp_total", aggfunc="mean").round(1))
